'use strict';
// The page of the board. It holds the board as the server last sent it and draws it anew after every change.
// What people typed is put into the page as text, never as HTML.

const $ = (id) => document.getElementById(id);
let board = { version: 0, columns: [], cards: [] };
let editing = null;      // the card in the dialog, as it was when it was opened
let dragged = null;      // the number of the card that is being dragged
let adding = null;       // the column whose box for a new card is open, or 'column' for the box for a new column
let renaming = null;     // the column whose name is being typed
let draft = '';          // what is in that box, which drawing anew must not lose
let busy = 0;            // changes that the server has not answered

function el(tag, props = {}, ...children) {
  const e = document.createElement(tag);
  for (const [name, value] of Object.entries(props)) {
    if (name === 'class') e.className = value;
    else if (name.startsWith('on')) e.addEventListener(name.slice(2), value);
    else if (name in e) e[name] = value;
    else e.setAttribute(name, value);
  }
  e.append(...children.filter(Boolean));
  return e;
}

// ---- the server ----

async function call(method, path, body) {
  const options = { method, headers: {} };
  if (body) { options.headers['Content-Type'] = 'application/json'; options.body = JSON.stringify(body); }
  let response;
  try { response = await fetch(path, options); } catch { throw new Error('The server cannot be reached.'); }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw Object.assign(new Error(data.error || `The server answered ${response.status}.`), { status: response.status });
  return data;
}

// Takes a board from the server. An answer can come after a newer one, so an older board is not taken.
function take(next, whatever = false) {
  if (!whatever && next.version < board.version) return;
  board = next;
  draw();
}

async function refresh(all = false) {
  try {
    const answer = await call('GET', all ? '/api/board' : `/api/board?since=${board.version}`);
    $('status').textContent = '';
    if (!answer.unchanged) take(answer, all);
  } catch (error) {
    $('status').textContent = error.message;
  }
}

// One change. If it is refused, says why and shows the board as it is.
async function change(method, path, body) {
  busy += 1;
  try {
    take(await call(method, path, body));
    return true;
  } catch (error) {
    toast(error.message);
    await refresh(true);
    return false;
  } finally {
    busy -= 1;
  }
}

let toastTimer;
function toast(text) {
  $('toast').textContent = text;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $('toast').textContent = ''; }, 5000);
}

// ---- moving cards and columns ----

const cardById = (id) => board.cards.find((card) => card.id === id);
const cardsOf = (column) => board.cards.filter((card) => card.column === column);

// Into a column, before another card or (null) at the end. Shown at once, then told to the server.
function move(id, column, before) {
  const card = cardById(id);
  if (!card || id === before) return;
  const cards = board.cards.filter((other) => other.id !== id);
  const at = cards.findIndex((other) => other.id === before);
  cards.splice(at < 0 ? cards.length : at, 0, { ...card, column });
  board = { ...board, cards };
  draw();
  change('POST', `/api/cards/${id}/move`, before === null ? { column } : { column, before });
}

// One place up (-1) or down (1) in its column.
function step(id, by) {
  const card = cardById(id);
  if (!card) return;
  const siblings = cardsOf(card.column);
  const to = siblings.findIndex((other) => other.id === id) + by;
  if (to < 0 || to >= siblings.length) return;
  move(id, card.column, by < 0 ? siblings[to].id : (siblings[to + 1]?.id ?? null));
}

function moveColumn(index, by) {
  const column = board.columns[index];
  const before = by < 0 ? board.columns[index - 1].id : board.columns[index + 2]?.id;
  change('POST', `/api/columns/${column.id}/move`, before === undefined ? {} : { before });
}

const placeholder = el('li', { class: 'placeholder', 'aria-hidden': 'true' });

function over(event, list) {
  if (dragged === null) return;
  event.preventDefault();
  const next = [...list.querySelectorAll('.card:not(.dragging)')].find((card) => {
    const box = card.getBoundingClientRect();
    return event.clientY < box.top + box.height / 2;
  });
  list.insertBefore(placeholder, next ?? null);
}

function drop(event, column) {
  if (dragged === null) return;
  event.preventDefault();
  let next = placeholder.nextElementSibling;
  while (next && next.classList.contains('dragging')) next = next.nextElementSibling;
  const id = dragged;
  dragged = null;
  placeholder.remove();
  move(id, column, next ? Number(next.dataset.card) : null);
}

// ---- drawing ----

function day(date) {
  const two = (n) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`;
}

function dueBadge(due) {
  const today = day(new Date());
  const state = due < today ? 'overdue' : due === today ? 'today' : '';
  const [y, m, d] = due.split('-').map(Number);
  const date = new Date(y, m - 1, d);
  date.setFullYear(y);
  const shown = date.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: y === new Date().getFullYear() ? undefined : 'numeric' });
  return el('span', { class: `due ${state}`, title: state === 'overdue' ? 'Overdue' : state === 'today' ? 'Due today' : 'Due' }, shown);
}

function cardElement(card) {
  const badges = [card.due && dueBadge(card.due), card.text && el('span', { title: 'Has details' }, '≡ details')].filter(Boolean);
  return el('li', {
    class: `card ${card.label}`,
    tabIndex: 0,
    draggable: true,
    'data-card': card.id,
    'aria-keyshortcuts': 'Enter Alt+ArrowLeft Alt+ArrowRight Alt+ArrowUp Alt+ArrowDown',
    onclick: () => openEditor(card.id),
    onkeydown: (event) => cardKey(event, card),
    ondragstart: (event) => {
      dragged = card.id;
      event.dataTransfer.effectAllowed = 'move';
      event.dataTransfer.setData('text/plain', String(card.id));
      event.target.classList.add('dragging');
    },
    ondragend: () => { dragged = null; placeholder.remove(); draw(); },
  }, el('span', { class: 'title' }, card.title), badges.length > 0 && el('span', { class: 'badges' }, ...badges));
}

function cardKey(event, card) {
  if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault();
    openEditor(card.id);
    return;
  }
  if (!event.altKey || !event.key.startsWith('Arrow')) return;
  event.preventDefault();
  const columns = board.columns.map((column) => column.id);
  const at = columns.indexOf(card.column);
  if (event.key === 'ArrowLeft' && at > 0) move(card.id, columns[at - 1], null);
  if (event.key === 'ArrowRight' && at < columns.length - 1) move(card.id, columns[at + 1], null);
  if (event.key === 'ArrowUp') step(card.id, -1);
  if (event.key === 'ArrowDown') step(card.id, 1);
}

// The box for a new card or a new column: Enter adds, Escape closes.
function typing(field, add) {
  field.value = draft;
  field.dataset.typing = 'yes';                // draw() puts the cursor here
  field.addEventListener('input', () => { draft = field.value; });
  field.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') { event.preventDefault(); add(); }
    if (event.key === 'Escape') close();
  });
  return field;
}

function open(what, text = '') {
  adding = what;
  renaming = null;
  draft = text;
  draw();
}

function close() {
  adding = null;
  renaming = null;
  draw();
}

// Adds what is in the box; if the server refuses it, it stays there to be changed.
async function addFromBox(path, field, more) {
  const text = draft.replace(/\s+/g, ' ').trim();
  if (!text) return false;
  draft = '';
  const added = await change('POST', path, { ...more, [field]: text });
  if (!added) { draft = text; draw(); }
  return added;
}

function addCardBox(column) {
  const add = () => addFromBox('/api/cards', 'title', { column: column.id });
  const field = el('textarea', { rows: 2, maxLength: 200, placeholder: 'What needs doing?', 'aria-label': `New card in ${column.name}` });
  return el('div', { class: 'add-box' }, typing(field, add),
    el('div', {},
      el('button', { type: 'button', class: 'primary', onclick: add }, 'Add'),
      el('button', { type: 'button', onclick: close }, 'Close')));
}

function renameBox(column) {
  const save = async () => {
    const name = draft.trim();
    if (name && name !== column.name && !await change('PATCH', `/api/columns/${column.id}`, { name })) return;
    close();
  };
  return typing(el('input', { class: 'column-name', maxLength: 40, 'aria-label': 'Column name; Enter saves, Escape cancels' }), save);
}

function matches(card, query) {
  return !query || card.title.toLowerCase().includes(query) || card.text.toLowerCase().includes(query);
}

function columnElement(column, index, query) {
  const all = cardsOf(column.id);
  const shown = all.filter((card) => matches(card, query));
  const name = renaming === column.id
    ? renameBox(column)
    : el('button', { type: 'button', class: 'column-name', title: 'Rename', onclick: () => { renaming = column.id; adding = null; draft = column.name; draw(); } }, column.name);
  const list = el('ul', { class: 'cards', 'aria-label': `Cards in ${column.name}` }, ...shown.map(cardElement));
  const tool = (label, sign, disabled, run) => el('button', { type: 'button', 'aria-label': label, title: label, disabled, onclick: run }, sign);
  return el('section', {
    class: 'column',
    'aria-label': column.name,
    'data-column': column.id,
    ondragover: (event) => over(event, list),
    ondrop: (event) => drop(event, column.id),
  },
  el('header', {}, name,
    el('span', { class: 'count' }, query ? `${shown.length}/${all.length}` : String(all.length)),
    el('div', { class: 'tools' },
      tool(`Move ${column.name} left`, '←', index === 0, () => moveColumn(index, -1)),
      tool(`Move ${column.name} right`, '→', index === board.columns.length - 1, () => moveColumn(index, 1)),
      tool(`Delete ${column.name}`, '×', false, () => {
        if (all.length > 0) toast('Move or delete the cards of the column first.');
        else if (confirm(`Delete the column “${column.name}”?`)) change('DELETE', `/api/columns/${column.id}`);
      }))),
  list,
  adding === column.id ? addCardBox(column) : el('button', { type: 'button', class: 'add', onclick: () => open(column.id) }, '+ Add a card'));
}

function newColumn() {
  if (adding !== 'column') return el('div', { class: 'new-column' }, el('button', { type: 'button', onclick: () => open('column') }, '+ Add a column'));
  const add = async () => { if (await addFromBox('/api/columns', 'name', {})) close(); };
  return el('div', { class: 'new-column' }, el('form', { onsubmit: (event) => event.preventDefault() },
    typing(el('input', { maxLength: 40, placeholder: 'Name of the column', 'aria-label': 'Name of the new column' }), add),
    el('button', { type: 'button', class: 'primary', onclick: add }, 'Add')));
}

function draw() {
  if (dragged !== null) return;        // drawing anew would lose the card in the hand; dragend draws
  const focused = document.activeElement?.dataset?.card;
  const typed = document.activeElement?.dataset?.typing ? [document.activeElement.selectionStart, document.activeElement.selectionEnd] : null;
  const query = $('search').value.trim().toLowerCase();
  const scrolled = [...document.querySelectorAll('.cards')].map((list) => list.scrollTop);
  $('board').replaceChildren(...board.columns.map((column, index) => columnElement(column, index, query)), newColumn());
  document.querySelectorAll('.cards').forEach((list, i) => { list.scrollTop = scrolled[i] ?? 0; });
  if (focused) document.querySelector(`[data-card="${focused}"]`)?.focus();
  const field = document.querySelector('[data-typing]');
  if (field && !$('editor').open) {
    field.focus();
    if (typed) field.setSelectionRange(...typed);
  }
}

// ---- the dialog of a card ----

const FIELDS = ['title', 'text', 'due', 'label', 'column'];

function notice(text) {
  $('notice').textContent = text;
  $('notice').hidden = !text;
}

function fill(card) {
  const fields = $('form').elements;
  fields.column.replaceChildren(...board.columns.map((column) => el('option', { value: column.id }, column.name)));
  for (const name of FIELDS) fields[name].value = card[name];
}

function openEditor(id) {
  const card = cardById(id);
  if (!card) return;
  editing = { ...card };
  fill(card);
  notice('');
  const when = (moment) => new Date(moment).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
  $('meta').textContent = `Created ${when(card.created)}, changed ${when(card.updated)}`;
  $('editor').showModal();
}

function closeEditor() {
  editing = null;
  $('editor').close();
}

// Somebody else was first. What the user has not touched now shows theirs; what the user typed stays.
async function conflict() {
  await refresh(true);
  const latest = cardById(editing.id);
  if (!latest) { notice('Somebody deleted this card. Copy what you need, then cancel.'); return; }
  const fields = $('form').elements;
  const typed = Object.fromEntries(FIELDS.map((name) => [name, fields[name].value]));
  const untouched = FIELDS.filter((name) => typed[name] === String(editing[name]));
  fill(latest);
  for (const name of FIELDS) if (!untouched.includes(name)) fields[name].value = typed[name];
  editing = { ...latest };
  notice('Somebody else changed this card in the meantime. Check what is here now, then save again, or cancel to keep theirs.');
}

$('form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const fields = $('form').elements;
  const card = editing;
  const wanted = { title: fields.title.value.trim(), text: fields.text.value, due: fields.due.value, label: fields.label.value };
  const column = Number(fields.column.value);
  try {
    if (Object.keys(wanted).some((name) => wanted[name] !== card[name])) {
      take(await call('PATCH', `/api/cards/${card.id}`, { version: card.version, ...wanted }));
    }
    if (column !== card.column) take(await call('POST', `/api/cards/${card.id}/move`, { column }));
    closeEditor();
  } catch (error) {
    if (error.status === 409 || error.status === 404) await conflict();
    else notice(error.message);
  }
});

$('cancel').addEventListener('click', closeEditor);
$('editor').addEventListener('close', () => { editing = null; });
$('up').addEventListener('click', () => step(editing.id, -1));
$('down').addEventListener('click', () => step(editing.id, 1));
$('delete').addEventListener('click', async () => {
  if (!confirm(`Delete “${editing.title}”?`)) return;
  const id = editing.id;
  closeEditor();
  await change('DELETE', `/api/cards/${id}`);
});

// ---- start ----

$('search').addEventListener('input', draw);
document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
setInterval(() => { if (!document.hidden && busy === 0 && dragged === null) refresh(); }, 3000);   // what others changed
refresh(true);
