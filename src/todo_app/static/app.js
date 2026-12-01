"use strict";

const SAVE_TIMEOUT_MS = 10000;
const LEAVE_FALLBACK_MS = 400;

let currentTasks = [];

/**
 * API を呼び出す。10 秒で打ち切り、通信の失敗・時間切れ・成功以外の応答はすべて例外にそろえる。
 * @param {string} method HTTP のメソッド
 * @param {string} path API のパス
 * @param {object} [body] JSON で送る本文
 * @returns {Promise<any>} 応答の JSON（本文が無ければ null）
 */
async function _callApi(method, path, body) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), SAVE_TIMEOUT_MS);
  try {
    const options = { method: method, signal: controller.signal, headers: {} };
    if (body !== undefined) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }
    const response = await fetch(path, options);
    if (!response.ok) {
      throw new Error("HTTP " + response.status);
    }
    if (response.status === 204) {
      return null;
    }
    return await response.json();
  } finally {
    clearTimeout(timer);
  }
}

/**
 * やること 1 件の行を作る。チェック欄・文・削除ボタンと、完了の見た目をここでまとめて作る。
 * @param {{id:number,text:string,done:boolean}} task やること
 * @returns {HTMLLIElement} 行の要素
 */
function _createTaskRow(task) {
  const row = document.createElement("li");
  row.className = "task-item" + (task.done ? " done" : "");
  row.dataset.id = String(task.id);

  const check = document.createElement("button");
  check.type = "button";
  check.className = "task-check";
  check.setAttribute("role", "checkbox");
  check.setAttribute("aria-checked", task.done ? "true" : "false");
  check.setAttribute("aria-label", "完了");
  check.textContent = "✓";
  check.addEventListener("click", function () {
    toggleTask(task.id);
  });

  const text = document.createElement("span");
  text.className = "task-text";
  text.textContent = task.text;

  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "delete-button";
  remove.textContent = "削除";
  remove.addEventListener("click", function () {
    deleteTask(task.id);
  });

  row.append(check, text, remove);
  return row;
}

/**
 * 受け取った配列の順に一覧を作り直し、0 件の文言の表示を切り替える。
 * @param {Array<{id:number,text:string,done:boolean}>} tasks 表示するやること
 * @param {{appearId?:number,bounceId?:number}} [effects] 動きを付ける行の id
 */
function renderTaskList(tasks, effects) {
  const marks = effects || {};
  currentTasks = tasks.slice();
  const list = document.getElementById("task-list");
  const rows = currentTasks.map(function (task) {
    const row = _createTaskRow(task);
    if (task.id === marks.appearId) {
      row.classList.add("task-appear");
    }
    if (task.id === marks.bounceId) {
      row.querySelector(".task-check").classList.add("check-bounce");
    }
    return row;
  });
  list.replaceChildren(...rows);
  document.getElementById("empty-message").hidden = currentTasks.length > 0;
}

/**
 * 失敗の文言を出す、または隠す。
 * @param {boolean} visible 真なら出し、偽なら隠す
 */
function showSaveError(visible) {
  document.getElementById("save-error").hidden = !visible;
}

/**
 * 一覧の API を呼び、一覧を描く。失敗したときは一覧の場所を空のままにし、文言も出さない。
 */
async function loadTasks() {
  try {
    const tasks = await _callApi("GET", "/api/tasks");
    renderTaskList(tasks);
  } catch (error) {
    document.getElementById("task-list").replaceChildren();
  }
}

/**
 * 入力欄の文を登録する。空・空白だけなら何もしない。
 * 成功したら一番上に行を足して入力欄を空にし、失敗したら失敗の文言を出して入力欄の文を残す。
 */
async function submitNewTask() {
  const input = document.getElementById("task-input");
  const text = input.value.trim();
  if (text === "") {
    return;
  }
  try {
    const task = await _callApi("POST", "/api/tasks", { text: text });
    renderTaskList([task].concat(currentTasks), { appearId: task.id });
    input.value = "";
    showSaveError(false);
  } catch (error) {
    showSaveError(true);
  }
  input.focus();
}

/**
 * 押された行の今の状態の逆を保存する。成功したら見た目を変え、完了になったときはチェック欄を弾ませる。
 * @param {number} taskId やることの id
 */
async function toggleTask(taskId) {
  const target = currentTasks.find(function (task) {
    return task.id === taskId;
  });
  if (!target) {
    return;
  }
  try {
    const updated = await _callApi("PATCH", "/api/tasks/" + taskId, { done: !target.done });
    const tasks = currentTasks.map(function (task) {
      return task.id === taskId ? updated : task;
    });
    renderTaskList(tasks, updated.done ? { bounceId: taskId } : {});
    showSaveError(false);
  } catch (error) {
    showSaveError(true);
  }
}

/**
 * やることを削除する。成功したら行をふわっと消してから取り除き、失敗したら失敗の文言を出して行を残す。
 * @param {number} taskId やることの id
 */
async function deleteTask(taskId) {
  try {
    await _callApi("DELETE", "/api/tasks/" + taskId);
  } catch (error) {
    showSaveError(true);
    return;
  }
  showSaveError(false);
  currentTasks = currentTasks.filter(function (task) {
    return task.id !== taskId;
  });
  const row = document.querySelector('.task-item[data-id="' + taskId + '"]');
  if (!row) {
    renderTaskList(currentTasks);
    return;
  }
  let finished = false;
  const finish = function () {
    if (finished) {
      return;
    }
    finished = true;
    row.remove();
    document.getElementById("empty-message").hidden = currentTasks.length > 0;
  };
  row.addEventListener("animationend", finish);
  setTimeout(finish, LEAVE_FALLBACK_MS);
  row.classList.add("task-leave");
}

document.getElementById("task-form").addEventListener("submit", function (event) {
  event.preventDefault();
  submitNewTask();
});

document.getElementById("task-input").focus();
loadTasks();
