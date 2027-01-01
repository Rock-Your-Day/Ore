// Runs programs built with -t "wasm wasi", in browsers and in Node. It answers the few functions of WASI that such a
// program imports; what a program does not import it cannot do.
//
//   import { run } from './wasm.mjs';
//   const { code, out } = await run(bytes, { args, env, stdin, files, write });
//
// bytes: the program (or a compiled WebAssembly.Module). args: texts. env: the environment, names and values.
// stdin, and files by name: Uint8Array or text.
// write(fd, bytes): takes the output; without it, everything written comes back as out, a text. files is a Map or an
// object and holds the new contents afterwards. In Node: node tools/wasm.mjs PROGRAM ARGUMENT...
const bytesOf = (x) => typeof x === 'string' ? new TextEncoder().encode(x) : x;
class Exit { constructor(code) { this.code = code; } }

export function host({ args = ['program'], env = {}, stdin = '', files = {}, write } = {}) {
  let memory; const input = bytesOf(stdin); let at = 0; const open = new Map(); let out = '';
  const text = new TextDecoder(); const mem = () => new DataView(memory.buffer); const part = (p, n) => new Uint8Array(memory.buffer, p >>> 0, n >>> 0);
  const isMap = files instanceof Map; const dirs = new Set(['']);
  // A handle refers to a file, even if its name is removed or replaced. All opens share its contents.
  const entries = new Map();
  const get = (name) => {
    if (entries.has(name)) return entries.get(name);
    const data = isMap ? files.get(name) : Object.hasOwn(files, name) ? files[name] : undefined;
    if (data === undefined) return undefined;
    const file = { name, data: bytesOf(data) };
    entries.set(name, file);
    return file;
  };
  const store = (file, data) => {
    file.data = data;
    if (file.name === null) return;
    if (isMap) files.set(file.name, data);
    else Object.defineProperty(files, file.name, { value: data, writable: true, enumerable: true, configurable: true });
  };
  const unlink = (file) => {
    entries.delete(file.name);
    if (isMap) files.delete(file.name); else delete files[file.name];
    file.name = null;
  };
  const keys = () => isMap ? [...files.keys()] : Object.keys(files);
  const path = (p, n) => { const parts = []; for (const s of new TextDecoder().decode(part(p, n)).split('/')) { if (s === '..') parts.pop(); else if (s !== '' && s !== '.') parts.push(s); } return parts.join('/'); };
  const isDir = (k) => dirs.has(k) || keys().some((f) => f.startsWith(k + '/')); const parent = (k) => k.includes('/') ? k.slice(0, k.lastIndexOf('/')) : '';
  // pieces of memory, read from or written to one after the other
  const pieces = (list, count, done, f) => { let sum = 0; for (let i = 0; i < count; i++) { const p = mem().getUint32(list + 8 * i, true), n = mem().getUint32(list + 8 * i + 4, true); const got = f(part(p, n)); sum += got; if (got < n) break; } mem().setUint32(done, sum, true); return 0; };
  const print = write || ((fd, b) => { out += text.decode(b, { stream: true }); });
  const wasi = {
    fd_write(fd, list, count, done) {
      if (fd === 1 || fd === 2) return pieces(list, count, done, (b) => { print(fd, b.slice()); return b.length; });
      const f = open.get(fd); if (!f || !f.writes) return 8; if (f.dir) return 31;
      return pieces(list, count, done, (b) => {
        const old = f.file.data; if (f.appends) f.at = old.length;
        const now = f.at + b.length > old.length ? new Uint8Array(f.at + b.length) : old.slice(); if (now.length > old.length) now.set(old);
        now.set(b, f.at); f.at += b.length; store(f.file, now); return b.length;
      });
    },
    fd_read(fd, list, count, done) {
      if (fd === 0) return pieces(list, count, done, (b) => { const n = Math.min(b.length, input.length - at); b.set(input.subarray(at, at + n)); at += n; return n; });
      const f = open.get(fd); if (!f || !f.reads) return 8; if (f.dir) return 31;
      return pieces(list, count, done, (b) => { const d = f.file.data.subarray(f.at, f.at + b.length); b.set(d); f.at += d.length; return d.length; });
    },
    fd_close: (fd) => open.delete(fd) ? 0 : 8,
    fd_seek(fd, by, from, result) {
      const f = open.get(fd); if (!f) return fd < 3 ? 70 : 8; if (f.dir) return 31;
      const to = Number(by) + (from === 0 ? 0 : from === 1 ? f.at : f.file.data.length); if (to < 0) return 28;
      f.at = to; mem().setBigUint64(result, BigInt(to), true); return 0;
    },
    fd_sync: (fd) => open.has(fd) ? 0 : 8,
    fd_filestat_get(fd, p) { const f = open.get(fd); if (!f) return 8; part(p, 64).fill(0); mem().setUint8(p + 16, f.dir ? 3 : 4); mem().setBigUint64(p + 32, BigInt(f.dir ? 0 : f.file.data.length), true); return 0; },
    path_open(dir, look, p, n, how, rights, more, flags, result) {
      const name = path(p, n); let old = get(name); const folder = old === undefined && isDir(name); const writes = (rights & 64n) !== 0n;
      if (folder && (writes || how & 1)) return 31; if (how & 2 && !folder) return old === undefined ? 44 : 54;
      if (old !== undefined && (how & 5) === 5) return 20;
      if (old === undefined && !folder) { if (!(how & 1) || !isDir(parent(name))) return 44; }
      if (!folder && (old === undefined || how & 8)) {
        if (!old) { old = { name }; entries.set(name, old); }
        store(old, new Uint8Array(0));
      }
      let fd = 4; while (open.has(fd)) fd++;
      open.set(fd, { file: old, path: name, at: 0, dir: folder, reads: (rights & 2n) !== 0n, writes, appends: (flags & 1) !== 0 }); mem().setUint32(result, fd, true); return 0;
    },
    // what is directly in a folder: names of files, and the folders that were made or that files are in
    fd_readdir(fd, p, n, cookie, done) {
      const f = open.get(fd); if (!f) return 8; if (!f.dir) return 54;
      const prefix = f.path === '' ? '' : f.path + '/'; const found = new Map();
      for (const k of [...keys(), ...dirs]) {
        if (k === '' || !k.startsWith(prefix)) continue;
        const rest = k.slice(prefix.length); const cut = rest.indexOf('/');
        if (cut >= 0) found.set(rest.slice(0, cut), 3);
        else if (!found.has(rest)) found.set(rest, dirs.has(k) ? 3 : 4);
      }
      // records of 24 bytes (next place, number, length of the name, kind) and the name; the last may be cut off
      let used = 0; let next = 0;
      for (const [name, kind] of found) {
        if (++next <= Number(cookie)) continue;
        const b = bytesOf(name); const one = new Uint8Array(24 + b.length); const v = new DataView(one.buffer);
        v.setBigUint64(0, BigInt(next), true); v.setUint32(16, b.length, true); v.setUint8(20, kind); one.set(b, 24);
        const fits = Math.min(one.length, (n >>> 0) - used); part(p + used, fits).set(one.subarray(0, fits)); used += fits;
        if (fits < one.length) break;
      }
      mem().setUint32(done, used, true); return 0;
    },
    path_unlink_file(dir, p, n) { const k = path(p, n), file = get(k); if (!file) return isDir(k) ? 31 : 44; unlink(file); return 0; },
    path_remove_directory(dir, p, n) { const k = path(p, n); if (get(k) !== undefined) return 54; if (keys().some((f) => f.startsWith(k + '/')) || [...dirs].some((d) => d.startsWith(k + '/'))) return 55; return dirs.delete(k) ? 0 : 44; },
    path_create_directory(dir, p, n) { const k = path(p, n); if (get(k) !== undefined || isDir(k)) return 20; if (!isDir(parent(k))) return 44; dirs.add(k); return 0; },
    path_rename(dir, p, n, dir2, q, m) {
      const from = path(p, n), to = path(q, m); const d = get(from);
      if (d === undefined) return isDir(from) ? 58 : 44; if (!isDir(parent(to))) return 44; if (get(to) === undefined && isDir(to)) return 31;
      if (from !== to) {
        const replaced = get(to);
        if (replaced) unlink(replaced);
        unlink(d);
        d.name = to;
        entries.set(to, d);
        store(d, d.data);
      }
      return 0;
    },
    clock_time_get(id, precision, p) { const ms = id === 0 ? Date.now() : performance.now(); mem().setBigUint64(p, BigInt(Math.round(ms * 1e6)), true); return 0; },
    random_get(p, n) { for (let i = 0; i < n; i += 65536) crypto.getRandomValues(part(p + i, Math.min(65536, n - i))); return 0; },
    args_sizes_get(count, size) { mem().setUint32(count, args.length, true); mem().setUint32(size, args.reduce((s, a) => s + bytesOf(a).length + 1, 0), true); return 0; },
    args_get(list, p) { args.forEach((a, i) => { const b = bytesOf(a); mem().setUint32(list + 4 * i, p, true); part(p, b.length).set(b); mem().setUint8(p + b.length, 0); p += b.length + 1; }); return 0; },
    environ_sizes_get(count, size) { const e = Object.entries(env); mem().setUint32(count, e.length, true); mem().setUint32(size, e.reduce((s, [k, v]) => s + bytesOf(`${k}=${v}`).length + 1, 0), true); return 0; },
    environ_get(list, p) { Object.entries(env).forEach(([k, v], i) => { const b = bytesOf(`${k}=${v}`); mem().setUint32(list + 4 * i, p, true); part(p, b.length).set(b); mem().setUint8(p + b.length, 0); p += b.length + 1; }); return 0; },
    proc_exit(code) { throw new Exit(code); },
    sched_yield: () => 0,
    // one directory, called "/": all files are in it; and the same as "."
    fd_prestat_get(fd, p) { if (fd !== 3 && fd !== 4 || open.has(fd)) return 8; if (fd === 4) return 8; mem().setUint32(p, 0, true); mem().setUint32(p + 4, 1, true); return 0; },
    fd_prestat_dir_name(fd, p, n) { if (fd !== 3) return 8; part(p, 1)[0] = 46; return 0; },
  };
  return { imports: { wasi_snapshot_preview1: wasi }, start(instance) {
    memory = instance.exports.memory;
    try { instance.exports._start(); } catch (e) { if (!(e instanceof Exit)) throw e; return { code: e.code, out }; }
    return { code: 0, out };
  } };
}
export async function run(program, options) {
  const h = host(options); const m = program instanceof WebAssembly.Module ? program : await WebAssembly.compile(program);
  return h.start(await WebAssembly.instantiate(m, h.imports));
}

if (typeof process !== 'undefined' && process.versions?.node && process.argv[1]?.endsWith('wasm.mjs')) {
  // Node: the real input, output and files. Its functions are wrapped, because Node 22 crashes when a program with a
  // large memory calls them directly.
  // Leave tiering to Node. Forcing --no-liftoff can abort V8 when it compiles an indirect call.
  const { readFileSync } = await import('node:fs'); process.removeAllListeners('warning'); process.on('warning', () => {});
  const { WASI } = await import('node:wasi'); const args = process.argv.slice(2);
  const wasi = new WASI({ version: 'preview1', args, env: process.env, preopens: { '.': '.', '/': '/' }, returnOnExit: true });
  const imports = Object.fromEntries(Object.entries(wasi.wasiImport).map(([k, f]) => [k, (...a) => f(...a)]));
  process.exitCode = wasi.start(new WebAssembly.Instance(new WebAssembly.Module(readFileSync(args[0])), { wasi_snapshot_preview1: imports }));
}
