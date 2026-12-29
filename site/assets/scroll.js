/* A table wider than the screen fades at the side that has more, and can be moved with the arrow keys. */
(function () {
  "use strict";
  document.querySelectorAll(".scroll").forEach(function (box) {
    function mark() {
      var left = box.scrollWidth - box.clientWidth;
      box.classList.toggle("more", left - box.scrollLeft > 4);
      if (left > 4) box.tabIndex = 0; else box.removeAttribute("tabindex");
    }
    box.addEventListener("scroll", mark, { passive: true });
    window.addEventListener("resize", mark);
    var fold = box.closest("details");
    if (fold) fold.addEventListener("toggle", mark);
    mark();
  });
})();
