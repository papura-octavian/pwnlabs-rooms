// The list works without this file; with it, the list can be searched. What is chosen stands in the address, so it can be shared.
const find = document.querySelector('.find');
if (find) {
  const input = find.elements.q;
  const buttons = [...find.querySelectorAll('button')];
  const groups = [...document.querySelectorAll('.group')].map((group) => ({ group, rooms: [...group.querySelectorAll('.rooms > li')] }));
  const found = document.querySelector('.found');
  const address = new URLSearchParams(location.search);
  const chosen = { category: '', level: '' };
  for (const key of Object.keys(chosen)) {
    const wanted = address.get(key) ?? '';
    if (buttons.some((button) => button.dataset[key] === wanted)) chosen[key] = wanted;
  }
  input.value = address.get('q') ?? '';

  const show = () => {
    const words = input.value.toLowerCase().split(/[\s,]+/).filter(Boolean);
    let count = 0;
    for (const { group, rooms } of groups) {
      let here = 0;
      for (const room of rooms) {
        const fits = (!chosen.category || room.dataset.category === chosen.category) && (!chosen.level || room.dataset.level === chosen.level)
          && words.every((word) => room.dataset.words.includes(word));
        room.hidden = !fits;
        here += fits;
      }
      group.hidden = !here;
      count += here;
    }
    for (const button of buttons) {
      const key = 'category' in button.dataset ? 'category' : 'level';
      button.setAttribute('aria-pressed', button.dataset[key] === chosen[key]);
    }
    const filtered = words.length || chosen.category || chosen.level;
    found.hidden = !filtered;
    found.textContent = count ? `${count} ${count === 1 ? 'room' : 'rooms'}` : 'No room fits. Try fewer words, or another level.';
    const next = new URLSearchParams(Object.entries({ ...chosen, q: input.value.trim() }).filter(([, value]) => value)).toString();
    history.replaceState(null, '', next ? `?${next}` : location.pathname);
  };

  for (const button of buttons) {
    button.dataset.name = button.textContent;
    button.addEventListener('click', () => {
      const key = 'category' in button.dataset ? 'category' : 'level';
      chosen[key] = button.dataset[key];
      show();
    });
  }
  input.addEventListener('input', show);
  find.addEventListener('submit', (event) => event.preventDefault());
  find.hidden = false;
  show();
}

for (const button of document.querySelectorAll('.copy')) {
  const label = button.textContent;
  button.hidden = false;
  button.addEventListener('click', async () => {
    const text = button.dataset.copy ?? document.getElementById(button.dataset.from).textContent;
    try {
      await navigator.clipboard.writeText(text);
      button.textContent = 'Copied';
    } catch {
      button.textContent = 'The browser did not allow it. Select the text instead.';
    }
    setTimeout(() => { button.textContent = label; }, 2000);
  });
}
