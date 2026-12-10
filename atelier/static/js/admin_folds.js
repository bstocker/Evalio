/* Blocs repliables du tableau de bord (listes de classe, recuperation
   d'e-mails) : l'enseignant replie ce qui ne lui sert pas, et le
   navigateur s'en souvient d'une visite a l'autre. Sans stockage
   (navigation privee), le bloc s'ouvre simplement deplie. */
(function () {
  "use strict";

  var PREFIX = "evalio-fold-";

  function read(key) {
    try { return window.localStorage.getItem(PREFIX + key); }
    catch (e) { return null; }
  }

  function write(key, value) {
    try { window.localStorage.setItem(PREFIX + key, value); }
    catch (e) { /* stockage indisponible : on oublie, sans plus */ }
  }

  document.querySelectorAll("details[data-fold]").forEach(function (fold) {
    var key = fold.getAttribute("data-fold");
    var saved = read(key);
    if (saved === "closed") fold.open = false;
    if (saved === "open") fold.open = true;
    fold.addEventListener("toggle", function () {
      write(key, fold.open ? "open" : "closed");
    });
  });
})();
