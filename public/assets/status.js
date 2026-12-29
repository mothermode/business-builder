// Fills every [data-lw-status] line with the founding round state from /api/status.
(function () {
  var MSG = {
    closed: function () { return "<strong>Builds are closed for now.</strong> The free reveal is still open."; },
    before: function () { return "<strong>Founding round: 10 builds, opening soon.</strong> Do your free reveal now and you'll get the link the moment it opens."; },
    open: function (j) { return "<strong>Founding round open now: " + j.spots_left + " of " + j.spots + " builds left.</strong> <a href=\"/checkout\" style=\"color:inherit;font-weight:700\">Claim a founding build &rarr;</a>"; },
    full: function () { return "<strong>The founding round is full.</strong> Do your free reveal now and you'll hear first when builds open again."; },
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
