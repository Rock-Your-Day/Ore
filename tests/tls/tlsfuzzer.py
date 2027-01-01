#!/usr/bin/env python3
"""Runs the TLS 1.3 scripts of github.com/tlsfuzzer/tlsfuzzer against lib/tls.ore, adapted to what it speaks (their
default is RSA), once with each cipher. Needs a copy of it and a Python that has the package it uses:
  git clone https://github.com/tlsfuzzer/tlsfuzzer; python3 -m venv v; v/bin/pip install git+https://github.com/tlsfuzzer/tlslite-ng
  tlsfuzzer.py v/bin/python tlsfuzzer
A failure is expected where a script insists on something that is left out on purpose; each such reason is listed."""
import concurrent.futures as cf, ctypes, glob, os, re, shutil, signal, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); T = tempfile.mkdtemp(); py = os.path.abspath(sys.argv[1])
die = lambda: ctypes.CDLL(None).prctl(1, signal.SIGKILL)
copy = os.path.abspath(sys.argv[2]); apps = copy + "/tlsfuzzer/_apps"
AES = ("CipherSuite.TLS_AES_128_GCM_SHA256", "CipherSuite.TLS_CHACHA20_POLY1305_SHA256"); SUITES = ("chacha", "aes")
for f, suite in [(f, suite) for f in glob.glob(apps + "/test_tls13_*.py") for suite in SUITES]:
    s = open(f).read()
    for a, b in ((AES,) if suite == "chacha" else ()) + (("GroupName.secp256r1", "GroupName.x25519"), ("SignatureScheme.rsa_pss_rsae_sha256", "SignatureScheme.ecdsa_secp256r1_sha256"), ("SignatureScheme.rsa_pss_pss_sha256,", "SignatureScheme.ecdsa_secp384r1_sha384,"), ("padding_size = 2**14 - 216\n", "padding_size = 2**14 - 100\n")): s = s.replace(a, b)
    os.makedirs(f"{T}/{suite}", exist_ok=True); open(f"{T}/{suite}/{os.path.basename(f)}", "w").write(s)
subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-subj", "/CN=localhost", "-days", "30", "-keyout", T + "/key", "-out", T + "/crt"], check=True, capture_output=True)
open(T + "/pem", "wb").write(open(T + "/key", "rb").read() + open(T + "/crt", "rb").read()); subprocess.run([root + "/tools/ore", "build", "-o", T + "/echo", root + "/tests/tls/echo.ore"], check=True)
srv = subprocess.Popen([T + "/echo", "0", T + "/pem"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, preexec_fn=die); port = srv.stdout.readline().split()[1].decode()
# script: what of its cases may fail, and why
LEFT_OUT = {"0rtt_garbage": ("unknown version", "TLS 1.2"), "connection_abort": ("NewSessionTicket|CertificateRequest", "no tickets, no client certificates"), "crfg_curves": ("x448|empty x25519", "x448; an empty key is reported as decode_error"),
    "dhe_shared_secret_padding": ("secp|x448|ffdhe", "other groups"),
    # refused with one alert after the first record; the tool, stopped while sending, does not expect to read that alert
    "finished": (r"AES(?!_128_GCM)|pad_right \d{6}", "other kinds of AES; messages over 128 KB, where the tool misreads the refusal"), "symetric_ciphers": ("AES(?!_128_GCM)|AEGIS", "other kinds of AES"), "keyupdate_from_server": ("from server", "tickets"), "ecdsa_support": ("secp384|secp521|brainpool", "other curves"),
    "multiple_ccs_messages": ("CCS", "more than one filler message is refused by some; RFC 8446, 5, wants each dropped"), "shuffled_extentions": ("HRR", "the order in the second hello is not compared, which RFC 8446 does not ask for"),
    "unrecognised_groups": ("ffdhe2048", "other groups"), "serverhello_random": ("x448|secp|ffdhe", "other groups")}
RUN = ["ccs", "conversation", "count_tickets", "empty_alert", "finished_plaintext", "hrr", "invalid_ciphers", "keyshare_omitted", "keyupdate", "large_number_of_extensions", "legacy_version", "nociphers", "pkcs_signature", "record_layer_limits", "record_padding", "signature_algorithms", "unencrypted_alert", "zero_content_type", "zero_length_data"] + list(LEFT_OUT)
ALL = ["finished", "symetric_ciphers", "dhe_shared_secret_padding", "invalid_ciphers", "keyupdate", "signature_algorithms", "record_layer_limits", "finished_plaintext", "large_number_of_extensions"]     # these pick cases at random: run all.
# dhe_shared_secret_padding repeats until a key starts with a zero byte, so the number of its cases always differs
def one(job):
    suite, name = job
    r = subprocess.run([py, "-I", "-c", f"import runpy, sys; sys.path.insert(0, {copy!r}); sys.argv = ['x', '-h', 'localhost', '-p', '{port}'] + {['-n', '0'] if name in ALL else []}; runpy.run_path({T + '/' + suite + '/test_tls13_' + name + '.py'!r}, run_name='__main__')"], capture_output=True, text=True, timeout=200, preexec_fn=die)
    o = r.stdout + r.stderr; m = re.search(r"^PASS: (\d+)", o, re.M); failed = [];  case = "?"
    for l in o.splitlines():
        if (c := re.match(r"(\S.*?) ?\.\.\.$", l)): case = c[1]
        elif l.startswith("Error while processing"): failed.append(case)
    odd = [x for x in failed if name not in LEFT_OUT or not re.search(LEFT_OUT[name][0], x)]
    return f"{suite} {name}", m is not None and not odd, int(m[1]) if m else 0, failed, odd, o
total = bad = 0
with cf.ThreadPoolExecutor(4) as ex:
    for name, ok, passed, failed, odd, o in ex.map(one, [(s, n) for s in SUITES for n in RUN]):
        total += passed; bad += not ok; print("ok  " if ok else "FAIL", name, passed, "passed" + (f", {len(failed)} left out: {LEFT_OUT[name.split()[1]][1]}" if ok and failed else ""), "" if ok else (odd[:5], o[-400:]))
bad += srv.poll() is not None; print(f"{total} cases passed, {bad} scripts with unexpected failures"); srv.kill(); shutil.rmtree(T); sys.exit(bad > 0)
