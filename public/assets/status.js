// Fills every [data-lw-status] line with the founding round state from /api/status.
(function () {
  var MSG = {
    before: function () { return "<strong>Founding round: 10 builds, opening Monday 14 December at 9am (AEDT).</strong> Do your free reveal now and you'll get the link the moment it opens."; },
    open: function (j) { return "<strong>Founding round open: " + j.spots_left + " of " + j.spots + " builds left.</strong> Closes Sunday 20 December, or sooner if they go. <a href=\"/checkout\" style=\"color:inherit;font-weight:700\">Claim a founding build &rarr;</a>"; },
    full: function () { return "<strong>The founding round is full.</strong> Builds open to everyone on 1 January. Do your free reveal now to be first in line."; },
    all: function () { return ""; }
  };
  fetch("/api/status", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (j) {
    window.LW_STATUS = j;
    var html = (MSG[j.phase] || MSG.before)(j);
    document.querySelectorAll("[data-lw-status]").forEach(function (el) {
      if (html) el.innerHTML = html; else el.style.display = "none";
    });
    if (j.builds_open) document.querySelectorAll("[data-lw-buy]").forEach(function (el) { el.hidden = false; });
    document.dispatchEvent(new CustomEvent("lw-status", { detail: j }));
  }).catch(function () {});
})();
