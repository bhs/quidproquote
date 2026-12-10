// Sorting the coverage table by a column heading, in the browser. The server has already put the rows in county-then-name
// order and numbered them (data-index); every row also carries the value of each column as a data attribute (the
// status rank of a cell, the count of known cells), so a heading sorts by that attribute, a second click reverses it,
// and rows that are equal keep the county-then-name order whichever way the column runs.
(function () {
  var table = document.getElementById('coverage-table');
  if (!table) return;
  var body = table.tBodies[0];
  var current = { key: null, direction: 1 };

  function compare(key, kind, a, b) {
    var x = a.dataset[key], y = b.dataset[key];
    return kind === 'number' ? Number(x) - Number(y) : x.localeCompare(y);
  }

  function sortBy(button) {
    var key = button.dataset.sort, kind = button.dataset.kind;
    var direction = current.key === key ? -current.direction : 1;
    var rows = Array.prototype.slice.call(body.rows);
    rows.sort(function (a, b) {
      return compare(key, kind, a, b) * direction || Number(a.dataset.index) - Number(b.dataset.index);
    });
    rows.forEach(function (row) { body.appendChild(row); });
    current = { key: key, direction: direction };
    Array.prototype.forEach.call(table.querySelectorAll('thead th'), function (th) {
      var own = th.querySelector('.sortbtn');
      th.setAttribute('aria-sort', own && own.dataset.sort === key ? (direction === 1 ? 'ascending' : 'descending') : 'none');
    });
  }

  Array.prototype.forEach.call(table.querySelectorAll('.sortbtn'), function (button) {
    button.addEventListener('click', function () { sortBy(button); });
  });
})();
