// The few words. One line at a time at the foot of the picture, each long enough to read, waiting while your finger is down. And the ways in, shown once, when you have not found them yourself.
export function makeWords(el, V) {
  let word = null; const queue = [], W = { get busy() { return !!word || queue.length > 0; } };
  const show = q => { word = { ...q, t: 0, end: Math.max(4.6, 2.2 + q.text.length * .062) }; el.textContent = q.text; el.classList.add('on'); el.classList.toggle('go', !!q.go); };
  W.say = (text, go) => { if (word) { if (queue.length < 2) queue.push({ text, go }); } else show({ text, go }); }; W.now = (text, go) => { queue.length = 0; word = null; show({ text, go }); };
  W.hush = () => { queue.length = 0; if (word) word.t = Math.max(word.t, word.end); };
  W.update = dt => { if (!word) return; if (!V.dragging || word.t > word.end) word.t += dt; if (word.t > word.end) { el.classList.remove('on'); if (word.t > word.end + .45) { word = null; const q = queue.shift(); if (q) show(q); } } };
  el.addEventListener('click', () => { const g = word?.go; if (g) { W.hush(); g(); } });
  return W;
}
