// Normalize dynamically-created SVG lines.  In HTML, an unquoted `class=edge/>`
// can be parsed with the slash included in the class value, so the SVG line
// misses the edge styles (and can be treated as malformed foreign content).
const edgeSvgObserver = new MutationObserver(() => {
  document.querySelectorAll('#svg line').forEach(line => {
    line.classList.add('edge');
    ['x1', 'y1', 'x2', 'y2'].forEach(name => {
      const value = Number(line.getAttribute(name));
      if (!Number.isFinite(value)) line.removeAttribute(name);
    });
  });
});
edgeSvgObserver.observe(document.getElementById('svg'), {childList: true, subtree: true});
