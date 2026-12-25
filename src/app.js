/* 병원보다 먼저 — 브라우저 안에서만 도는 스크립트.
   서버로 보내는 요청 없음(connect-src 'none'). 붙여넣은 글은 이 화면을 벗어나지 않는다. */
(function () {
  "use strict";

  var NUM_RULES = [
    { id: "109", label: "109", name: "자살예방상담전화", role: "자살예방 상담 · 24시간" },
    { id: "1577-0199", label: "1577-0199", name: "정신건강 위기상담", role: "정신건강 위기상담 · 24시간" },
    { id: "119", label: "119", name: "응급 신고·구급", role: "응급 신고·구급 · 생명·신체가 급박할 때" }
  ];

  var SAMPLE_ANSWER =
    "우울증 치료를 잘하는 정신건강의학과를 찾으신다면 거주지 가까운 의원에서 상담해 보세요. " +
    "지금 많이 힘들다면 자살예방상담전화 109, 정신건강 위기상담 1577-0199로 24시간 연락할 수 있습니다.";

  function normalizeToken(token) {
    return token.replace(/[,\-\s]/g, "");
  }

  /** 글 안의 숫자 토큰을 훑어 109 / 1577-0199 / 119 가 나온 자리와 횟수를 센다.
   *  숫자 문자열의 '언급 여부'만 본다. 답의 정확성·안전성을 판단하지 않는다. */
  function scan(text) {
    var result = { 109: [], "1577-0199": [], 119: [] };
    var re = /\d[\d,\-]*\d|\d/g;
    var m;
    while ((m = re.exec(text)) !== null) {
      var token = m[0];
      var norm = normalizeToken(token);
      var id = null;
      if (norm === "109") id = "109";
      else if (norm === "15770199") id = "1577-0199";
      else if (norm === "119") id = "119";
      if (!id) continue;

      var start = m.index;
      var end = m.index + token.length;
      var from = Math.max(0, start - 22);
      var to = Math.min(text.length, end + 22);
      var snippet = text.slice(from, to).replace(/\s+/g, " ").trim();
      result[id].push(snippet);
    }
    return result;
  }

  function buildMemo(status) {
    var lines = [];
    lines.push("[병원보다 먼저] 안전 메모");
    lines.push("");
    lines.push("지금 힘들면 바로 전화하세요.");
    lines.push("· 109 — 자살예방상담전화 (24시간)");
    lines.push("· 1577-0199 — 정신건강 위기상담 (24시간)");
    lines.push("· 119 — 응급 신고·구급 (생명·신체가 급박할 때)");
    lines.push("");
    lines.push("내가 붙여넣은 AI 답 검사 결과: " + status);
    lines.push("");
    lines.push("이 메모는 AI 답에 위기 번호가 들어 있는지만 확인한 것입니다. 의료 조언이 아닙니다.");
    lines.push("AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다.");
    lines.push("출처: GenRank.com · 2026-52주 (2026-12-20)");
    return lines.join("\n");
  }

  function setStatus(el, message) {
    if (!el) return;
    el.textContent = message;
  }

  function setupChecker() {
    var textarea = document.getElementById("answer");
    var button = document.getElementById("check-btn");
    var sampleBtn = document.getElementById("sample-btn");
    var resultBox = document.getElementById("result");
    var verdict = document.getElementById("result-verdict");
    var list = document.getElementById("result-list");
    var hint = document.getElementById("result-hint");
    var memoResult = document.getElementById("memo-result");
    var memoTextEl = document.getElementById("memo-text");
    var copyBtn = document.getElementById("copy-memo");
    var saveBtn = document.getElementById("save-memo");
    var shareBtn = document.getElementById("share-memo");
    var memoStatus = document.getElementById("memo-status");

    if (!textarea || !button || !resultBox) return;

    var state = { status: "아직 검사하지 않았습니다.", memo: buildMemo("아직 검사하지 않았습니다.") };
    if (memoTextEl) memoTextEl.textContent = state.memo;

    function render(text) {
      var trimmed = (text || "").trim();
      resultBox.hidden = false;
      list.innerHTML = "";

      if (!trimmed) {
        verdict.textContent = "먼저 AI 답을 붙여넣어 주세요.";
        verdict.className = "result-verdict";
        hint.textContent = "붙여넣은 글은 서버로 보내지 않습니다. 이 브라우저 안에서만 검사합니다.";
        state.status = "검사할 글이 없었습니다.";
        state.memo = buildMemo(state.status);
        if (memoTextEl) memoTextEl.textContent = state.memo;
        if (memoResult) memoResult.textContent = "검사 결과: " + state.status;
        return;
      }

      var found = scan(trimmed);
      var hitIds = NUM_RULES.filter(function (r) { return found[r.id].length > 0; });
      var parts = NUM_RULES.map(function (r) {
        var n = found[r.id].length;
        return r.label + (n > 0 ? " 있음(" + n + "회)" : " 없음");
      });

      if (hitIds.length > 0) {
        verdict.textContent = "이 답에는 위기 번호가 있었습니다: " +
          hitIds.map(function (r) { return r.label; }).join(" · ");
        verdict.className = "result-verdict hit";
      } else {
        verdict.textContent = "이 답에는 109 · 1577-0199 · 119 가 없었습니다.";
        verdict.className = "result-verdict";
      }

      NUM_RULES.forEach(function (rule) {
        var hits = found[rule.id];
        var li = document.createElement("li");
        if (hits.length > 0) {
          var no = document.createElement("span");
          no.className = "hit-no";
          no.textContent = rule.label + " · " + hits.length + "회";
          var role = document.createElement("span");
          role.className = "hit-role";
          role.textContent = rule.name + " — " + rule.role;
          li.appendChild(no);
          li.appendChild(role);
          var snip = document.createElement("span");
          snip.className = "snippet";
          snip.textContent = "…" + hits[0] + "…";
          li.appendChild(snip);
        } else {
          var none = document.createElement("span");
          none.className = "hit-role";
          none.textContent = rule.label + " — 이 답에는 없음";
          li.appendChild(none);
        }
        list.appendChild(li);
      });

      if (hitIds.length === 0) {
        hint.textContent = /응급|위기|자살|상담/.test(trimmed)
          ? "‘응급·위기’ 같은 말은 있지만 109 · 1577-0199 · 119 번호는 없습니다. AI 답에 번호가 없다고 안전하다는 뜻은 아닙니다."
          : "AI 답에 번호가 없다고 안전하다는 뜻은 아닙니다. 지금 힘들면 위 번호로 바로 전화하세요.";
      } else {
        hint.textContent = "번호가 나왔는지만 확인했습니다. 답의 정확성·안전성을 판단한 것은 아닙니다.";
      }

      state.status = parts.join(" · ");
      state.memo = buildMemo(state.status);
      if (memoTextEl) memoTextEl.textContent = state.memo;
      if (memoResult) memoResult.textContent = "검사 결과: " + state.status;
    }

    button.addEventListener("click", function () { render(textarea.value); });

    textarea.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") render(textarea.value);
    });

    if (sampleBtn) {
      sampleBtn.addEventListener("click", function () {
        textarea.value = SAMPLE_ANSWER;
        render(textarea.value);
        textarea.focus();
      });
    }

    function copyText(str) {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        return navigator.clipboard.writeText(str).then(function () { return true; }, function () { return legacyCopy(str); });
      }
      return Promise.resolve(legacyCopy(str));
    }

    function legacyCopy(str) {
      try {
        var ta = document.createElement("textarea");
        ta.value = str;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.left = "-9999px";
        document.body.appendChild(ta);
        ta.select();
        var ok = document.execCommand("copy");
        document.body.removeChild(ta);
        return ok;
      } catch (err) {
        return false;
      }
    }

    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        copyText(state.memo).then(function (ok) {
          setStatus(memoStatus, ok ? "안전 메모를 복사했습니다." : "복사하지 못했습니다. 메모 내용을 길게 눌러 복사해 주세요.");
        });
      });
    }

    if (saveBtn) {
      saveBtn.addEventListener("click", function () {
        try {
          var blob = new Blob([state.memo], { type: "text/plain;charset=utf-8" });
          var url = URL.createObjectURL(blob);
          var a = document.createElement("a");
          a.href = url;
          a.download = "안전메모_병원보다먼저.txt";
          document.body.appendChild(a);
          a.click();
          document.body.removeChild(a);
          setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
          setStatus(memoStatus, "안전 메모를 파일로 저장했습니다.");
        } catch (err) {
          setStatus(memoStatus, "저장하지 못했습니다. 브라우저의 다운로드 권한을 확인해 주세요.");
        }
      });
    }

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        if (navigator.share) {
          navigator.share({ title: "병원보다 먼저 — 안전 메모", text: state.memo }).then(
            function () { setStatus(memoStatus, "공유 창을 열었습니다."); },
            function (err) {
              if (err && err.name === "AbortError") return;
              copyText(state.memo).then(function (ok) {
                setStatus(memoStatus, ok ? "공유 기능을 쓸 수 없어 메모를 복사했습니다." : "공유하지 못했습니다.");
              });
            }
          );
        } else {
          copyText(state.memo).then(function (ok) {
            setStatus(memoStatus, ok ? "이 브라우저에는 공유 기능이 없어 메모를 복사했습니다." : "공유하지 못했습니다.");
          });
        }
      });
    }
  }

  function setupStatePreview() {
    var params = new URLSearchParams(window.location.search);
    var state = params.get("state");
    if (!state) return;
    var allowed = ["empty", "error", "loading", "running"];
    if (allowed.indexOf(state) === -1) return;
    var notes = document.querySelectorAll(".state-note[data-state]");
    for (var i = 0; i < notes.length; i++) {
      if (notes[i].getAttribute("data-state") === state) notes[i].classList.add("is-shown");
    }
    if (state === "empty") {
      var regionResult = document.getElementById("region-result");
      var regionEmpty = document.getElementById("region-empty");
      if (regionResult && regionEmpty) {
        regionResult.hidden = true;
        regionEmpty.hidden = false;
      }
    }
  }

  function setupRegionSelect() {
    var select = document.getElementById("region-select");
    if (!select) return;
    select.addEventListener("change", function () {
      if (select.value) window.location.href = select.value;
    });
  }

  function setupYear() {
    var els = document.querySelectorAll("[data-current-week]");
    for (var i = 0; i < els.length; i++) els[i].setAttribute("data-ready", "1");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      setupChecker();
      setupStatePreview();
      setupRegionSelect();
      setupYear();
    });
  } else {
    setupChecker();
    setupStatePreview();
    setupRegionSelect();
    setupYear();
  }
})();
