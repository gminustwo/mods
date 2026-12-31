// The front page's search and kinds. (Without it all mods are shown.)
const bar = document.querySelector('.filters'), field = bar.querySelector('input'), chips = [...bar.querySelectorAll('button')];
const cards = [...document.querySelectorAll('.cards li')], none = document.querySelector('.none');
let kind = '';
function show() {
  const words = field.value.toLowerCase().split(/\s+/).filter(Boolean);
  let any = false;
  for (const c of cards) {
    const fits = (!kind || c.dataset.kind === kind) && words.every(w => c.dataset.words.includes(w));
    c.hidden = !fits;
    any ||= fits;
  }
  none.hidden = any;
}
field.addEventListener('input', show);
for (const chip of chips) chip.addEventListener('click', () => {
  kind = chip.dataset.kind;
  for (const c of chips) c.setAttribute('aria-pressed', c === chip);
  show();
});
bar.hidden = false;
