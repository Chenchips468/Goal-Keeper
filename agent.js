/* Shared unified-coach chat widget. One agent, every tool: it can add/edit/remove
 * TASKS for a goal and add/edit/remove EXPERIENCE skills from any page. Pages provide
 * a small config (which goal is active, a situation line, an onApply hook) and three
 * element ids: #chat, #chat-input, #send-btn. See AgentChat.start(). */
(function () {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => (s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  // Collision-proof ids: Date.now() alone repeats within a millisecond (so several
  // tasks added in one approveAll could collide). A per-load counter guarantees
  // uniqueness, preventing a new task from reusing an old (completed) task's id.
  let _idc = 0;
  const uid = () => Date.now() * 1000 + (_idc++ % 1000);
  const today = () => new Date().toISOString().slice(0, 10);

  const DB = {
    goals: () => { const s = localStorage.getItem("goals_pool_db"); return s ? JSON.parse(s) : []; },
    saveGoals: (g) => localStorage.setItem("goals_pool_db", JSON.stringify(g)),
    profile: () => { const s = localStorage.getItem("experience_profile"); return s ? JSON.parse(s) : { notes: [], chat: [] }; },
    saveProfile: (p) => localStorage.setItem("experience_profile", JSON.stringify(p)),
  };

  let cfg = {};

  // ---- conversation storage: a standalone chatKey, else goal.chat, else profile.chat ----
  function loadChat() {
    if (cfg.chatKey) { const s = localStorage.getItem(cfg.chatKey); return s ? JSON.parse(s) : []; }
    if (cfg.goalId != null) {
      const g = DB.goals().find(x => x.id === cfg.goalId);
      return (g && g.chat) || [];
    }
    return DB.profile().chat || [];
  }
  function saveChat(arr) {
    if (cfg.chatKey) { localStorage.setItem(cfg.chatKey, JSON.stringify(arr)); return; }
    if (cfg.goalId != null) {
      const goals = DB.goals(); const g = goals.find(x => x.id === cfg.goalId);
      if (g) { g.chat = arr; DB.saveGoals(goals); }
    } else {
      const p = DB.profile(); p.chat = arr; DB.saveProfile(p);
    }
  }

  function activeGoal() { return cfg.goalId != null ? DB.goals().find(x => x.id === cfg.goalId) : null; }
  function currentTasks() {
    if (typeof cfg.getTasks === "function") return cfg.getTasks();
    const g = activeGoal(); return g ? (g.tasks || []).map(t => ({ title: t.title, status: t.status || "Pending" })) : [];
  }
  function currentSkills() { return (DB.profile().notes || []).map(n => ({ tag: n.tag, summary: n.text })); }

  // ---- describe an action for the proposal widget ----
  function describe(a) {
    switch (a.action) {
      case "add_task": return { cls: "add", ico: "＋", text: `Add task: “${a.title}”${a.goal ? ` (goal: ${a.goal})` : ""}${a.time_estimation ? ` · ${a.time_estimation}m` : ""}` };
      case "edit_task": return { cls: "edit", ico: "✎", text: `Edit ${a.targetTitle ? `“${a.targetTitle}”` : `task #${a.index}`}${a.title ? ` → “${a.title}”` : ""}${a.time_estimation ? ` · ${a.time_estimation}m` : ""}` };
      case "remove_task": return { cls: "remove", ico: "🗑", text: `Remove ${a.targetTitle ? `“${a.targetTitle}”` : `task #${a.index}`}` };
      case "set_task_status": {
        const done = a.to_status === "Completed";
        return { cls: done ? "add" : "edit", ico: done ? "✓" : "↩", text: `Mark ${a.targetTitle ? `“${a.targetTitle}”` : `task #${a.index}`} ${done ? "completed" : "not completed"}` };
      }
      case "edit_goal": return { cls: "edit", ico: "🎯", text: `Goal${a.title ? ` → rename “${a.title}”` : ""}${a.goal_type ? ` · type: ${a.goal_type}` : ""}` };
      case "add_skill": return { cls: "add", ico: "＋", text: `Add experience [${a.tag}]: “${a.summary}”` };
      case "edit_skill": return { cls: "edit", ico: "✎", text: `Edit ${a.targetText ? `“${a.targetText}”` : `experience #${a.index}`}${a.summary ? ` → “${a.summary}”` : ""}` };
      case "remove_skill": return { cls: "remove", ico: "🗑", text: `Remove ${a.targetText ? `“${a.targetText}”` : `experience #${a.index}`}` };
      case "generate_daily": return { cls: "add", ico: "⚡", text: `Generate today's tasks${a.hours ? ` for ${a.hours}h` : ""}` };
      case "clear_daily": return { cls: "remove", ico: "🗑", text: "Clear today's tasks" };
      case "complete_daily": return { cls: "add", ico: "✓", text: `Mark ${a.targetTitle ? `“${a.targetTitle}”` : `today's task #${a.index}`} finished` };
      case "uncomplete_daily": return { cls: "edit", ico: "↩", text: `Mark ${a.targetTitle ? `“${a.targetTitle}”` : `today's task #${a.index}`} not finished` };
      default: return { cls: "edit", ico: "•", text: a.action };
    }
  }

  function renderProposal(m, i) {
    const wrap = document.createElement("div"); wrap.className = "proposal";
    const rows = m.proposal.map((a, j) => {
      const d = describe(a);
      let ctrl;
      if (a.status === "approved") ctrl = `<span class="chg-state approved">✓</span>`;
      else if (a.status === "rejected") ctrl = `<span class="chg-state rejected">✕</span>`;
      else ctrl = `<span class="chg-btns">
        <button class="chg-btn ok" title="Approve" onclick="AgentChat.approve(${i},${j})">✓</button>
        <button class="chg-btn no" title="Reject" onclick="AgentChat.reject(${i},${j})">✕</button></span>`;
      return `<div class="change-row"><div class="change ${d.cls}"><span class="ico">${d.ico}</span><span>${esc(d.text)}</span></div>${ctrl}</div>`;
    }).join("");
    const pending = m.proposal.filter(a => a.status === "pending").length;
    const footer = m.proposal.length > 1 && pending
      ? `<div class="proposal-actions">
          <button class="pa-btn pa-approve" onclick="AgentChat.approveAll(${i})">Approve all (${pending})</button>
          <button class="pa-btn pa-reject" onclick="AgentChat.rejectAll(${i})">Reject all</button></div>` : "";
    wrap.innerHTML = `<div class="proposal-title">Proposed changes</div>${rows}${footer}`;
    return wrap;
  }

  function renderChat() {
    const chat = $("chat"); if (!chat) return;
    chat.innerHTML = "";
    loadChat().forEach((m, i) => {
      const div = document.createElement("div");
      div.className = "msg " + (m.role === "user" ? "user" : "bot");
      div.textContent = m.content;
      chat.appendChild(div);
      if (m.proposal && m.proposal.length) chat.appendChild(renderProposal(m, i));
    });
    chat.scrollTop = chat.scrollHeight;
  }

  // ---- apply a single staged action (id-based, order-safe) ----
  function applyOne(a) {
    // Page-specific actions (e.g. the daily planner's generate/clear) are handled
    // by a callback the page registers.
    if (a.action === "generate_daily" || a.action === "clear_daily" ||
        a.action === "complete_daily" || a.action === "uncomplete_daily" ||
        (cfg.dailyPlanner && a.action === "set_task_status")) {
      if (typeof cfg.onDailyAction === "function") cfg.onDailyAction(a);
      return;
    }
    if (a.action.endsWith("_skill")) return applySkill(a);
    return applyTask(a);
  }
  function applyTask(a) {
    const goals = DB.goals();
    let goal = cfg.goalId != null ? goals.find(x => x.id === cfg.goalId) : null;
    // add_task can target a named goal when none is active — find the best existing
    // match (exact, then contains) before creating a new goal as a last resort.
    if (!goal && a.action === "add_task") {
      const title = (a.goal || "").trim().toLowerCase();
      if (title) {
        goal = goals.find(g => (g.title || "").toLowerCase() === title)
            || goals.find(g => { const t = (g.title || "").toLowerCase(); return t && (t.includes(title) || title.includes(t)); });
      }
      // Fall back to the single existing goal if there's exactly one, before inventing one.
      if (!goal && goals.length === 1) goal = goals[0];
      if (!goal) { goal = { id: uid(), title: (a.goal || "").trim() || "New goal", status: "Active", dateAdded: today(), tasks: [] }; goals.push(goal); }
    }
    let addedRef = null;
    if (a.action === "add_task") {
      goal.tasks = goal.tasks || [];
      const nt = {
        id: uid(), title: a.title, phase: a.phase || "",
        estimatedMinutes: a.time_estimation ?? null,
        hours: a.time_estimation ? Math.round((a.time_estimation / 60) * 10) / 10 : null,
        status: "Pending"
      };
      goal.tasks.push(nt);
      addedRef = { goalId: goal.id, taskId: nt.id };
    } else if (goal) {
      if (a.action === "remove_task") goal.tasks = (goal.tasks || []).filter(t => t.id !== a.taskId);
      else if (a.action === "set_task_status") {
        const t = (goal.tasks || []).find(t => t.id === a.taskId);
        if (t) t.status = a.to_status;
      } else if (a.action === "edit_task") {
        const t = (goal.tasks || []).find(t => t.id === a.taskId);
        if (t) { if (a.title) t.title = a.title; if (a.phase) t.phase = a.phase; if (a.time_estimation != null) { t.estimatedMinutes = a.time_estimation; t.hours = Math.round((a.time_estimation / 60) * 10) / 10; } }
      } else if (a.action === "edit_goal") {
        if (a.title) goal.title = a.title;
        if (a.goal_type) { goal.classification = a.goal_type; goal.cadence = a.goal_type === "Develop a Habit" ? "Ongoing" : "Finishable"; }
      }
    }
    DB.saveGoals(goals);
    // Let the page react to a new task (e.g. the daily planner adds it to today's set).
    if (addedRef && typeof cfg.onTaskAdded === "function") cfg.onTaskAdded(addedRef, a);
  }
  function applySkill(a) {
    const p = DB.profile(); p.notes = p.notes || [];
    if (a.action === "add_skill") p.notes.push({ id: uid(), tag: a.tag, text: a.summary, date: today() });
    else if (a.action === "remove_skill") p.notes = p.notes.filter(n => n.id !== a.noteId);
    else if (a.action === "edit_skill") { const n = p.notes.find(n => n.id === a.noteId); if (n) { if (a.tag) n.tag = a.tag; if (a.summary) n.text = a.summary; } }
    DB.saveProfile(p);
  }

  function afterChange() { renderChat(); if (typeof cfg.onApply === "function") cfg.onApply(); }
  function pendingAt(i, j) {
    const chat = loadChat();
    const a = chat[i] && chat[i].proposal && chat[i].proposal[j];
    return (a && a.status === "pending") ? { chat, a } : null;
  }

  // Core send: push `text` (if any) as a user turn, call the agent, stage any actions.
  async function coreSend(text) {
    let chat = loadChat();
    if (text) chat.push({ role: "user", content: text });
    else if (chat.length) return;   // nothing to send outside the kickoff turn
    saveChat(chat); renderChat();

    const btn = $("send-btn"); const input = $("chat-input");
    if (btn) btn.disabled = true; if (input) input.disabled = true;
    const chatEl = $("chat");
    const typing = document.createElement("div");
    typing.className = "msg bot typing"; typing.textContent = "Coach is thinking…";
    chatEl.appendChild(typing); chatEl.scrollTop = chatEl.scrollHeight;

    const provider = localStorage.getItem("llm_provider") || "gemini";
    const g = activeGoal();
    try {
      const res = await fetch("/agent_chat", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: chat,
          goal_title: g ? g.title : null,
          current_tasks: currentTasks(),
          skills: currentSkills(),
          situation: cfg.situation || "",
          daily_planner: !!cfg.dailyPlanner,
          goal_titles: DB.goals().map(g => g.title).filter(Boolean),
          provider, model: localStorage.getItem("llm_model") || "",
          api_key: localStorage.getItem("api_key_" + provider) || ""
        })
      });
      const data = await res.json();
      typing.remove();
      if (!res.ok || data.error) throw new Error(data.message || data.error || ("HTTP " + res.status));

      chat = loadChat();
      const msg = { role: "assistant", content: data.reply || "(no reply)" };
      const acts = Array.isArray(data.actions) ? data.actions : [];
      const gg = activeGoal();
      const notes = DB.profile().notes || [];
      acts.forEach(a => {
        a.status = "pending";
        if ((a.action === "edit_task" || a.action === "remove_task" || a.action === "set_task_status") && gg && gg.tasks && gg.tasks[a.index - 1]) {
          a.taskId = gg.tasks[a.index - 1].id; a.targetTitle = gg.tasks[a.index - 1].title;
        }
        if ((a.action === "edit_skill" || a.action === "remove_skill") && notes[a.index - 1]) {
          a.noteId = notes[a.index - 1].id; a.targetText = notes[a.index - 1].text;
        }
        if ((a.action === "complete_daily" || a.action === "uncomplete_daily" ||
             (cfg.dailyPlanner && a.action === "set_task_status")) && typeof cfg.getTasks === "function") {
          const dt = cfg.getTasks(); if (dt[a.index - 1]) a.targetTitle = dt[a.index - 1].title;
        }
      });
      if (acts.length) msg.proposal = acts;
      chat.push(msg);
      saveChat(chat);
      // Auto-adopt goal classification (metadata, not an add/edit/remove) if unset.
      if (gg && data.goal_type && !gg.classification) {
        const goals = DB.goals(); const t = goals.find(x => x.id === gg.id);
        if (t) {
          t.classification = data.goal_type;
          t.cadence = data.goal_type === "Develop a Habit" ? "Ongoing" : "Finishable";
          // A habit recurs daily — set the trait automatically (no separate approval).
          if (data.goal_type === "Develop a Habit" && typeof t.daily !== "boolean") t.daily = true;
          if (Array.isArray(data.tags) && data.tags.length && !(t.tags && t.tags.length)) t.tags = data.tags;
          DB.saveGoals(goals);
        }
      }
      afterChange();
    } catch (e) {
      typing.remove();
      chat = loadChat(); chat.push({ role: "assistant", content: "⚠️ " + e.message }); saveChat(chat); renderChat();
    } finally {
      if (btn) btn.disabled = false; if (input) { input.disabled = false; input.focus(); }
    }
  }

  const api = {
    start(config) {
      cfg = config || {};
      renderChat();
      if (cfg.kickoff && loadChat().length === 0) api.send();
    },
    // Read the input box and send it (empty on the kickoff turn).
    send() {
      const input = $("chat-input"); const text = (input.value || "").trim();
      if (!text && loadChat().length) return;
      if (input) input.value = "";
      return coreSend(text);
    },
    // Send a message programmatically (returns a promise). Used by pages that drive
    // the conversation, e.g. the task page's feedback step.
    sendText(text) { return coreSend((text || "").trim()); },
    // Swap the situation line sent to the model on subsequent turns.
    setSituation(s) { cfg.situation = s || ""; },
    // Wipe the conversation for this screen and (if it kicks off) greet again.
    clearChat() {
      saveChat([]);
      renderChat();
      if (cfg.kickoff) api.send();
    },
    // Append a canned coach message locally (no LLM call).
    coachSay(text) { const chat = loadChat(); chat.push({ role: "assistant", content: text }); saveChat(chat); renderChat(); },
    // Inject an Approve/Reject proposal locally (no LLM call) — e.g. to ask permission
    // to create a task. Each action gets its own pending lifecycle status.
    propose(actions, message) {
      const chat = loadChat();
      const acts = (actions || []).map(a => Object.assign({}, a, { status: "pending" }));
      chat.push({ role: "assistant", content: message || "Proposed changes:", proposal: acts });
      saveChat(chat); renderChat();
    },
    approve(i, j) { const ctx = pendingAt(i, j); if (!ctx) return; applyOne(ctx.a); ctx.a.status = "approved"; saveChat(ctx.chat); afterChange(); },
    reject(i, j) { const ctx = pendingAt(i, j); if (!ctx) return; ctx.a.status = "rejected"; saveChat(ctx.chat); renderChat(); },
    approveAll(i) { const chat = loadChat(); const m = chat[i]; if (!m || !m.proposal) return; m.proposal.forEach(a => { if (a.status === "pending") { applyOne(a); a.status = "approved"; } }); saveChat(chat); afterChange(); },
    rejectAll(i) { const chat = loadChat(); const m = chat[i]; if (!m || !m.proposal) return; m.proposal.forEach(a => { if (a.status === "pending") a.status = "rejected"; }); saveChat(chat); renderChat(); },
    rerender: renderChat,
  };
  window.AgentChat = api;
  window.sendChat = api.send;   // pages wire inputs/buttons to sendChat()
})();
