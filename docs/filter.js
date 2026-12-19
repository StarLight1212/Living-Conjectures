'use strict';
const el = id => document.getElementById(id);
const query = el('q'), group = el('area');
const normalize = value => value.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase();
const entries = Array.from(document.querySelectorAll('.row'), row => ({
  row,
  text: normalize(row.innerText + ' ' + row.dataset.tags),
}));
function render() {
  const terms = normalize(query.value).split(/\s+/).filter(Boolean);
  let count = 0;
  for (const {row, text} of entries) {
    row.hidden = Boolean(group.value && row.dataset.group !== group.value) || !terms.every(t => text.includes(t));
    if (!row.hidden) count++;
  }
  el('total').textContent = count + ' / ' + entries.length;
  el('empty').hidden = count > 0;
}
el('filters').hidden = false;
query.addEventListener('input', render);
group.addEventListener('change', render);
el('clear').addEventListener('click', () => {
  query.value = group.value = '';
  render();
  query.focus();
});
render();
