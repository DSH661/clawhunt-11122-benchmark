/* TideHR 招聘漏斗数据看板 — bootstrap.
 * Exposes window.__funnel (spec §6) and renders the initial view.
 */
(function () {
  "use strict";

  function main() {
    var data = window.__FUNNEL_DATA__;
    if (!data || !Array.isArray(data.records)) {
      document.body.insertAdjacentHTML("afterbegin",
        "<div style='padding:16px;color:#b3382c'>无法加载数据：js/data.js 缺失或格式错误。</div>");
      return;
    }
    var Engine = window.FunnelEngine.Engine;
    var engine = new Engine(data.records, 11122);

    window.__funnel = {
      reset: function () {
        engine.reset();
        window.FunnelRender.render(engine.snapshot());
        return undefined;
      },
      setFilters: function (partial) {
        engine.setFilters(partial);
        window.FunnelRender.render(engine.snapshot());
        return undefined;
      },
      step: function (n) {
        engine.step(n);
        window.FunnelRender.render(engine.snapshot());
        return undefined;
      },
      snapshot: function () { return engine.snapshot(); }
    };

    var restored = window.FunnelInput.restore();
    if (restored) {
      try { engine.setFilters(restored); } catch (e) { engine.reset(); }
    }
    window.FunnelRender.render(engine.snapshot());
    window.FunnelInput.init(restored || undefined);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", main);
  } else {
    main();
  }
})();
