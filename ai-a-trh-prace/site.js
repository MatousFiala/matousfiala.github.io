// Progressive enhancement only: the text and the occupation tables are already in the HTML. Charts: charts.js.
(() => {
// Full table: sort and filter
const T = document.getElementById('occupations');
if (T) {
  const body = T.tBodies[0], rows = [...body.rows], q = document.getElementById('q'), out = document.getElementById('count');
  q.closest('.find').hidden = false;
  const filter = () => {
    const s = q.value.trim().toLowerCase(); let n = 0;
    rows.forEach(r => { const ok = r.textContent.toLowerCase().includes(s); r.hidden = !ok; n += ok; });
    out.textContent = `${n} of ${rows.length} occupations`;
  };
  q.addEventListener('input', filter); filter();
  [...T.tHead.rows[0].cells].forEach((th, i) => {
    th.innerHTML = `<button type="button">${th.innerHTML}</button>`;
    th.firstChild.addEventListener('click', () => {
      const num = th.classList.contains('n') || th.dataset.num != null;
      const cur = th.getAttribute('aria-sort'), dir = cur ? (cur === 'ascending' ? -1 : 1) : (num ? -1 : 1);
      [...T.tHead.rows[0].cells].forEach(o => o.removeAttribute('aria-sort'));
      th.setAttribute('aria-sort', dir > 0 ? 'ascending' : 'descending');
      const v = r => r.cells[i].dataset.s ?? r.cells[i].textContent;
      rows.sort((a, b) => {
        const x = v(a), y = v(b);
        if (num) { if (x === '' || y === '') return (x === '') - (y === ''); return (x - y) * dir; }
        return x.localeCompare(y) * dir;
      }).forEach(r => body.appendChild(r));
    });
  });
}
})();
