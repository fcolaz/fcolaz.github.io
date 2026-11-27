// BibTeX: the button opens the entry on the page (without JavaScript it downloads the .bib file)
document.addEventListener("click", function (ev) {
  var t = ev.target.closest(".bib-toggle");
  if (t) {
    ev.preventDefault();
    var box = document.getElementById(t.getAttribute("aria-controls"));
    var open = box.hidden;
    box.hidden = !open;
    t.setAttribute("aria-expanded", String(open));
    return;
  }
  var c = ev.target.closest(".bib-copy");
  if (c) {
    var text = c.parentNode.querySelector("pre").textContent;
    var done = function () { c.textContent = "Copied"; setTimeout(function () { c.textContent = "Copy"; }, 1500); };
    if (navigator.clipboard) {
      navigator.clipboard.writeText(text).then(done, function () { selectText(c.parentNode.querySelector("pre")); });
    } else {
      selectText(c.parentNode.querySelector("pre"));
    }
  }
});
function selectText(el) {
  var r = document.createRange(); r.selectNodeContents(el);
  var s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
}
