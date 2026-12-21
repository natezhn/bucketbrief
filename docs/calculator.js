'use strict';

// All usage in decimal GB. Round the final invoice once per provider.
function estimate(stored, moveCents, months, existing = true) {
  const billed = Math.max(0, stored - 10);
  const allowance = 3 * stored;
  const total = months.reduce((sum, gb) => sum + gb, 0);
  const excess = months.reduce((sum, gb) => sum + Math.max(0, gb - allowance), 0);
  const hidden = excess - Math.max(0, total - 12 * allowance);
  const low = Math.round(billed * (existing ? 3 * 150 + 9 * 185 : 12 * 185) / 100);
  const high = Math.round(billed * (existing ? 2 * 150 + 10 * 185 : 12 * 185) / 100);
  const b2 = Math.round(billed * 695 * 365 / 30000) + moveCents + excess;
  return {low, high, b2, total, excess, hidden, allowance};
}

function mount() {
  const get = id => document.getElementById(id);
  const money = cents => (cents / 100).toLocaleString('en-US', {
    style: 'currency', currency: 'USD'
  });
  const tb = gb => (gb / 1000).toLocaleString('en-US');
  const range = (lo, hi) => lo === hi ? money(lo) : money(lo) + ' – ' + money(hi);
  const fields = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ').map(name => {
    const label = document.createElement('label');
    label.innerHTML = '<span class="bar" aria-hidden="true"><i></i><i></i></span>' +
      name + '<input type="number" required min="0" max="1000000" step="0.001" aria-label="' +
      name + ' downloads in TB">';
    get('months').append(label);
    return label.querySelector('input');
  });

  function render() {
    const existing = get('plan').value === 'existing';
    get('rate').textContent = existing
      ? 'R2 storage costs $0.015 per GB-month until March 15, 2027, then $0.0185.'
      : 'R2 storage costs $0.0185 per GB-month. This estimate assumes a full year starting January 1, 2027.';
    const valid = [...fields, get('stored'), get('fee')].every(input => input.validity.valid);
    const months = fields.map(input => Math.round(input.valueAsNumber * 1000));
    const capacity = Math.round(get('stored').valueAsNumber * 1000);
    const peak = Math.max(1, ...months);
    fields.forEach((input, i) => {
      const [within, above] = input.parentElement.querySelectorAll('i');
      within.style.height = (valid ? 100 * Math.min(months[i], capacity * 3) / peak : 0) + '%';
      above.style.height = (valid ? 100 * Math.max(0, months[i] - capacity * 3) / peak : 0) + '%';
    });
    get('costs').hidden = !valid;
    if (!valid) {
      get('answer').textContent = 'Check the highlighted values';
      get('reason').textContent = 'Use positive storage, nonnegative downloads and costs, up to 3 decimal places for TB and 2 for dollars.';
      get('insight').textContent = '';
      return;
    }
    const {low, high, b2, total, hidden, excess, allowance} =
      estimate(capacity, Math.round(get('fee').valueAsNumber * 100), months, existing);
    const stale = Date.now() >= Date.UTC(2027, 0, 20);
    get('answer').textContent = stale ? 'Historical rates · verify pricing first'
      : b2 > high ? 'Stay on R2 · save ' + range(b2 - high, b2 - low)
      : b2 < low ? 'Move to B2 · save ' + range(low - b2, high - b2)
      : 'No clear cost winner';
    get('reason').textContent = 'B2 includes ' + tb(allowance) +
      ' TB of direct downloads per month. Overage adds ' + money(excess) + ' this year.';
    get('r2').textContent = range(low, high);
    get('b2').textContent = money(b2);
    get('insight').textContent = 'Across ' + tb(total) + ' TB of annual downloads, ' +
      (hidden ? 'using the monthly average would understate B2 costs by ' + money(hidden) + '.'
              : 'the monthly average gives the same B2 total.') +
      ' Unused allowance does not carry over to peak months.';
  }

  function preset(id) {
    for (const key of ['even', 'burst']) get(key).setAttribute('aria-pressed', String(id === key));
    fields.forEach((input, i) => { input.value = id === 'even' ? 37.5 : i < 9 ? 25 : 75; });
    render();
  }
  get('even').onclick = () => preset('even');
  get('burst').onclick = () => preset('burst');
  document.addEventListener('input', event => {
    if (fields.includes(event.target)) {
      for (const key of ['even', 'burst']) get(key).setAttribute('aria-pressed', 'false');
    }
    render();
  });
  preset('burst');
}
if (typeof document !== 'undefined') mount();
if (typeof module !== 'undefined') module.exports = estimate;
