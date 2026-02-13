/*
 * 🧠 Logic for Main Dashboard
 * Вынесено из HTML для чистоты кода
 */

// === КОНСТАНТЫ ===
const MY_USER_ID = '12263821'; // ID авторизованного пользователя (главный юзер)
const MY_USER_NAME = 'Алина Иванова';
const SM1_USER_ID = '6037972';
const SM1_REWRITE_USER_ID = '7233486';
const MAX_HISTORY_ITEMS = 200;
const HISTORY_STORAGE_KEY = 'amocrm_task_history';
const AUTO_UPDATE_INTERVAL = 30000; // 30 секунд

// === ПЕРЕМЕННЫЕ ===
let employees = [];
let selectedUserId = null;
let selectedTasks = new Set();
let autoUpdateInterval = null;
let tasksCache = {}; // Кеш задач: { "userId": { tasks: [...], expired_count: 0, loadedAt: timestamp } }
let taskHistory = []; // История: [{ task: {...}, time: timestamp }]

// Инициализация при загрузке страницы
window.onload = async () => {
    const savedTheme = localStorage.getItem('tasksMonitorTheme');
    if (savedTheme === 'light') {
        document.body.setAttribute('data-theme', 'light');
        document.getElementById('themeToggle').textContent = '🌙 Темная тема';
    }
    // Тёмная тема по умолчанию (уже установлена в HTML)
    
    loadHistory(); // Загружаем историю из localStorage
    await loadEmployees();
    loadManagersForSelect(); // Загружаем менеджеров для выпадающего списка
    
    // Обновляем заголовок вкладки
    updatePageTitle();
};

// Очистка интервала при закрытии
window.onbeforeunload = () => {
    if (autoUpdateInterval) {
        clearInterval(autoUpdateInterval);
    }
};

// Открыть карточку сделки
function openLeadCard(leadId) {
    const modal = document.getElementById('leadModal');
    const iframe = document.getElementById('leadCardFrame');
    iframe.src = `/card?lead_id=${leadId}`;
    modal.classList.add('active');
}

// Закрыть карточку (вызывается из iframe)
function closeLeadCard() {
    const modal = document.getElementById('leadModal');
    const iframe = document.getElementById('leadCardFrame');
    modal.classList.remove('active');
    iframe.src = '';
    
    // Обновляем задачи текущего пользователя
    if (selectedUserId === MY_USER_ID) {
        loadTasks(MY_USER_ID, false);
    }
}

// Слушаем сообщения от iframe
window.addEventListener('message', (event) => {
    if (event.data === 'closeLeadCard') {
        closeLeadCard();
    }
});

// === ЗАГОЛОВОК ВКЛАДКИ ===
function updatePageTitle() {
    const myTasks = tasksCache[MY_USER_ID];
    if (myTasks && myTasks.tasks.length > 0) {
        const expired = myTasks.expired_count || 0;
        if (expired > 0) {
            document.title = `(🔴${expired}) AmoCRM Tasks`;
        } else {
            document.title = `(${myTasks.tasks.length}) AmoCRM Tasks`;
        }
    } else {
        document.title = 'AmoCRM Tasks Monitor';
    }
}

// === ИНИЦИАЛИЗАЦИЯ ИСТОРИИ ===
function loadHistory() {
    try {
        const saved = localStorage.getItem(HISTORY_STORAGE_KEY);
        taskHistory = saved ? JSON.parse(saved) : [];
        updateHistoryBadge();
    } catch (e) {
        console.error('Ошибка загрузки истории:', e);
        taskHistory = [];
    }
}

function saveHistory() {
    try {
        // Ограничиваем размер
        if (taskHistory.length > MAX_HISTORY_ITEMS) {
            taskHistory = taskHistory.slice(-MAX_HISTORY_ITEMS);
        }
        localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(taskHistory));
        updateHistoryBadge();
    } catch (e) {
        console.error('Ошибка сохранения истории:', e);
    }
}

// Добавить задачу в историю (только если её там ещё нет)
function addToHistory(task) {
    // Проверяем, есть ли уже задача с таким ID
    const exists = taskHistory.some(h => h.task.id === task.id);
    if (exists) return; // Уже есть — не добавляем
    
    taskHistory.push({
        task: { ...task },
        time: Date.now()
    });
    saveHistory();
}

function updateHistoryBadge() {
    const badge = document.getElementById('historyBadge');
    if (taskHistory.length > 0) {
        badge.textContent = taskHistory.length;
        badge.style.display = 'inline';
    } else {
        badge.style.display = 'none';
    }
}

// === DIFF ОБНОВЛЕНИЕ ===
function diffTasks(oldTasks, newTasks, userId) {
    const oldMap = new Map(oldTasks.map(t => [t.id, t]));
    const newMap = new Map(newTasks.map(t => [t.id, t]));
    
    const added = [];
    const removed = [];
    const changed = [];
    
    // Найти удалённые (были, но нет)
    for (const [id, task] of oldMap) {
        if (!newMap.has(id)) {
            removed.push(task);
        }
    }
    
    // Найти добавленные (не было, но есть)
    for (const [id, task] of newMap) {
        if (!oldMap.has(id)) {
            added.push(task);
            // Если это мой пользователь — записываем в историю
            if (userId === MY_USER_ID) {
                addToHistory(task);
            }
        } else {
            // Проверяем изменения
            const oldTask = oldMap.get(id);
            if (oldTask.date !== task.date || oldTask.expired !== task.expired) {
                changed.push(task);
            }
        }
    }
    
    return { added, removed, changed };
}

// Загрузка списка сотрудников при старте
async function loadEmployees() {
    try {
        const response = await fetch('/api/employees');
        employees = await response.json();
        
        // Проверяем, есть ли главный юзер в списке
        const mainUserExists = employees.some(e => e.user_id === MY_USER_ID);
        
        if (!mainUserExists) {
            // Добавляем главного юзера автоматически
            try {
                const addResponse = await fetch('/api/employees', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ user_id: MY_USER_ID, name: MY_USER_NAME })
                });
                if (addResponse.ok) {
                    const newEmployee = await addResponse.json();
                    employees.unshift(newEmployee); // Добавляем в начало
                }
            } catch (e) {
                console.error('Не удалось добавить главного юзера:', e);
            }
        } else {
            // Перемещаем главного юзера в начало списка
            const mainUserIndex = employees.findIndex(e => e.user_id === MY_USER_ID);
            if (mainUserIndex > 0) {
                const [mainUser] = employees.splice(mainUserIndex, 1);
                employees.unshift(mainUser);
            }
        }
        
        renderEmployees();
        
        // Если ничего не выбрано, выбираем главного юзера
        if (employees.length > 0 && !selectedUserId) {
            selectEmployee(MY_USER_ID);
        }
    } catch (error) {
        console.error('Ошибка загрузки сотрудников:', error);
    }
}

// Отрисовка списка сотрудников
function renderEmployees() {
    const container = document.getElementById('employeesList');
    
    if (employees.length === 0) {
        container.innerHTML = `
            <div class="empty-state" style="padding: 50px 20px;">
                <p style="color: var(--text-muted); font-size: 14px;">
                    Нет добавленных сотрудников.<br>
                    Добавьте первого выше ↑
                </p>
            </div>
        `;
        return;
    }

    container.innerHTML = employees.map((emp, index) => {
        const isMainUser = emp.user_id === MY_USER_ID;
        return `
        <div class="employee-card ${selectedUserId === emp.user_id ? 'active' : ''} ${isMainUser ? 'main-user' : ''}" 
             onclick="selectEmployee('${emp.user_id}')" 
             data-user-id="${emp.user_id}"
             style="animation-delay: ${index * 0.05}s">
            <div class="employee-header">
                <span class="employee-id">${isMainUser ? '👑 ' : ''}${emp.name || 'ID: ' + emp.user_id}</span>
                <span class="task-badge" data-tasks-count="${emp.user_id}">
                    ${emp.tasks_count > 0 ? '🔥 ' + emp.tasks_count : '0'} задач
                    ${emp.expired_count > 0 ? '<span class="expired-badge">🔴 ' + emp.expired_count + '</span>' : ''}
                </span>
            </div>
            <div class="employee-footer">
                <span style="font-size: 11px; color: var(--text-muted);">ID: ${emp.user_id}</span>
                ${isMainUser ? '' : `<button class="btn btn-danger" onclick="event.stopPropagation(); deleteEmployee('${emp.user_id}')">🗑️</button>`}
            </div>
        </div>
    `}).join('');
}

// Обновить счётчик задач у конкретного сотрудника (без перерендера всего списка)
function updateEmployeeTaskCount(userId, tasksCount, expiredCount) {
    const badge = document.querySelector(`[data-tasks-count="${userId}"]`);
    if (badge) {
        badge.innerHTML = `
            ${tasksCount > 0 ? '🔥 ' + tasksCount : '0'} задач
            ${expiredCount > 0 ? '<span class="expired-badge">🔴 ' + expiredCount + '</span>' : ''}
        `;
        // Анимация обновления
        badge.style.transform = 'scale(1.1)';
        setTimeout(() => badge.style.transform = 'scale(1)', 200);
    }
    
    // Обновляем данные в массиве employees
    const emp = employees.find(e => e.user_id === userId);
    if (emp) {
        emp.tasks_count = tasksCount;
        emp.expired_count = expiredCount;
    }
}

// Добавление сотрудника
async function addEmployee() {
    const idInput = document.getElementById('employeeId');
    const nameInput = document.getElementById('employeeName');
    const userId = idInput.value.trim();
    const userName = nameInput.value.trim();

    if (!userId) {
        alert('Введите ID сотрудника');
        idInput.focus();
        return;
    }

    try {
        const response = await fetch('/api/employees', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ user_id: userId, name: userName })
        });

        if (response.ok) {
            idInput.value = '';
            nameInput.value = '';
            await loadEmployees();
            loadManagersForSelect(); // Загружаем менеджеров для выпадающего списка
            selectEmployee(userId);
        } else {
            const error = await response.json();
            alert(error.error || 'Ошибка добавления сотрудника');
        }
    } catch (error) {
        alert('Ошибка: ' + error.message);
    }
}

// Удаление сотрудника
async function deleteEmployee(userId) {
    if (!confirm(`Удалить сотрудника ${userId}?`)) return;

    try {
        await fetch(`/api/employees/${userId}`, {
            method: 'DELETE'
        });

        if (selectedUserId === userId) {
            selectedUserId = null;
            showEmptyState();
        }

        await loadEmployees();
        loadManagersForSelect(); // Загружаем менеджеров для выпадающего списка
    } catch (error) {
        alert('Ошибка удаления: ' + error.message);
    }
}

// Выбор сотрудника
function selectEmployee(userId) {
    const isNewEmployee = selectedUserId !== userId;
    selectedUserId = userId;
    
    // Обновляем активный класс без полного перерендера
    document.querySelectorAll('.employee-card').forEach(card => {
        card.classList.toggle('active', card.dataset.userId === userId);
    });
    
    // Если есть кеш — показываем сразу, потом обновляем в фоне
    if (isNewEmployee && tasksCache[userId]) {
        renderTasksFromCache(userId);
        loadTasks(userId, false); // тихое обновление в фоне
    } else {
        loadTasks(userId, isNewEmployee); // loader только если нет кеша
    }
    
    // Запускаем автообновление ВСЕХ сотрудников (если ещё не запущено)
    startAutoUpdateAll();
}

// Автообновление ВСЕХ сотрудников каждые 30 секунд
function startAutoUpdateAll() {
    if (autoUpdateInterval) return; // Уже запущено
    
    autoUpdateInterval = setInterval(async () => {
        console.log('🔄 Автообновление всех сотрудников...');
        
        for (const emp of employees) {
            await loadTasks(emp.user_id, false);
            // Небольшая пауза между запросами чтобы не нагружать сервер
            await new Promise(r => setTimeout(r, 500));
        }
        
        // Обновляем заголовок вкладки
        updatePageTitle();
        
    }, AUTO_UPDATE_INTERVAL);
}

// Рендер задач из кеша (мгновенно)
function renderTasksFromCache(userId) {
    const cached = tasksCache[userId];
    if (!cached) return;
    
    const container = document.getElementById('tasksContainer');
    const title = document.getElementById('contentTitle');
    
    const employee = employees.find(e => e.user_id === userId);
    const employeeName = employee?.name || `ID: ${userId}`;
    title.textContent = `Задачи: ${employeeName}`;
    
    renderTasksTable(container, cached.tasks);
}

// Общая функция рендера таблицы задач
function renderTasksTable(container, tasks, animate = true) {
    if (tasks.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <h3>Задач нет</h3>
                <p>У этого сотрудника пока нет активных задач</p>
            </div>
        `;
        return;
    }

    container.innerHTML = `
        <div class="actions-panel" id="actionsPanel" style="display: flex; align-items: center; gap: 12px; padding: 12px 16px; background: var(--container-bg); border-radius: 8px; margin-bottom: 12px; border: 1px solid var(--border-color);">
                <span id="selectedCount" style="font-weight: 500;">Выбрано: 0</span>
                <button class="btn" onclick="reassignToMe()" disabled id="btnToMe" style="padding: 6px 12px;">На себя</button>
                <button class="btn" onclick="reassignToSM1()" disabled id="btnToSM1" style="padding: 6px 12px;">На СМ1</button>
                <select id="selectResponsible" onchange="reassignToSelected()" disabled style="padding: 6px 12px; background: var(--container-bg); border: 1px solid var(--border-color); border-radius: 6px; color: var(--text-primary);">
                    <option value="">Выбрать ответственного...</option>
                </select>
                <button class="btn" onclick="clearSelection()" disabled id="btnClear" style="padding: 6px 12px;">Отмена</button>
            </div>
            <div class="table-container">
            <table class="tasks-table">
                <thead>
                    <tr>
                        <th style="width: 40px;"><input type="checkbox" onclick="toggleSelectAll(this)" title="Выбрать все"></th>
                        <th>ID</th>
                        <th>Сделка</th>
                        <th>Задача</th>
                        <th>Дата</th>
                        <th>Ответственный</th>
                        <th>Статус</th>
                    </tr>
                </thead>
                <tbody id="tasksTableBody">
                    ${tasks.map((task, index) => `
                        <tr data-task-id="${task.id}" ${animate ? `style="animation: fadeInUp 0.5s ease-out forwards; animation-delay: ${index * 0.04}s"` : ''}>
                            <td onclick="event.stopPropagation()"><input type="checkbox" class="task-checkbox" data-task-id="${task.id}" onchange="toggleTaskSelection(${task.id})"></td>
                            <td onclick="openLeadCard(${task.lead_id})" style="cursor:pointer">${task.id}</td>
                            <td onclick="openLeadCard(${task.lead_id})" style="cursor:pointer">
                                <a href="${task.lead_url}" onclick="event.stopPropagation()" target="_blank" class="task-link">
                                    ${task.lead_name}
                                </a>
                            </td>
                            <td onclick="openLeadCard(${task.lead_id})" style="cursor:pointer">${task.task_text}</td>
                            <td onclick="openLeadCard(${task.lead_id})" style="cursor:pointer">${task.date}</td>
                            <td onclick="openLeadCard(${task.lead_id})" style="cursor:pointer">${task.responsible}</td>
                            <td class="${task.expired ? 'status-expired' : 'status-active'}">
                                ${task.expired ? '🔴 Просрочена' : '✅ Активна'}
                            </td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}

// Diff-обновление таблицы (без полного перерендера)
function updateTasksTableDiff(container, oldTasks, newTasks, diff) {
    const tbody = container.querySelector('#tasksTableBody');
    if (!tbody) {
        // Нет таблицы — рендерим полностью
        renderTasksTable(container, newTasks, true);
        return;
    }
    
    // Удаляем исчезнувшие строки с анимацией
    for (const task of diff.removed) {
        const row = tbody.querySelector(`tr[data-task-id="${task.id}"]`);
        if (row) {
            row.classList.add('task-row-exit');
            setTimeout(() => row.remove(), 300);
        }
    }
    
    // Добавляем новые строки с анимацией
    for (const task of diff.added) {
        const newRow = document.createElement('tr');
        newRow.dataset.taskId = task.id;
        newRow.classList.add('task-row-enter');
        newRow.innerHTML = `
            <td onclick="event.stopPropagation()"><input type="checkbox" class="task-checkbox" data-task-id="${task.id}" onchange="toggleTaskSelection(${task.id})"></td>
                            <td onclick="openLeadCard(${task.lead_id})" style="cursor:pointer">${task.id}</td>
            <td>
                <a href="${task.lead_url}" target="_blank" class="task-link">
                    ${task.lead_name}
                </a>
            </td>
            <td onclick="openLeadCard(${task.lead_id})" style="cursor:pointer">${task.task_text}</td>
            <td onclick="openLeadCard(${task.lead_id})" style="cursor:pointer">${task.date}</td>
            <td onclick="openLeadCard(${task.lead_id})" style="cursor:pointer">${task.responsible}</td>
            <td class="${task.expired ? 'status-expired' : 'status-active'}">
                ${task.expired ? '🔴 Просрочена' : '✅ Активна'}
            </td>
        `;
        tbody.insertBefore(newRow, tbody.firstChild);
        setTimeout(() => newRow.classList.remove('task-row-enter'), 300);
    }
    
    // Обновляем изменившиеся строки
    for (const task of diff.changed) {
        const row = tbody.querySelector(`tr[data-task-id="${task.id}"]`);
        if (row) {
            row.classList.add('task-row-update');
            // Обновляем только изменившиеся ячейки
            const cells = row.querySelectorAll('td');
            cells[3].textContent = task.date;
            cells[5].className = task.expired ? 'status-expired' : 'status-active';
            cells[5].textContent = task.expired ? '🔴 Просрочена' : '✅ Активна';
            setTimeout(() => row.classList.remove('task-row-update'), 500);
        }
    }
    
    // Если список стал пустым
    if (newTasks.length === 0) {
        setTimeout(() => renderTasksTable(container, [], false), 350);
    }
}

// Загрузка задач
async function loadTasks(userId, showLoader = null) {
    const container = document.getElementById('tasksContainer');
    const title = document.getElementById('contentTitle');
    
    // Находим имя сотрудника
    const employee = employees.find(e => e.user_id === userId);
    const employeeName = employee?.name || `ID: ${userId}`;
    title.textContent = `Задачи: ${employeeName}`;
    
    // Показываем loader только если нет кеша и явно запрошено
    const hasCache = !!tasksCache[userId];
    const shouldShowLoader = showLoader === true && !hasCache;
    
    if (shouldShowLoader) {
        container.innerHTML = `
            <div class="loading">
                <div class="spinner"></div>
                Загрузка задач...
            </div>
        `;
    }

    try {
        const response = await fetch(`/api/tasks/${userId}`);
        const data = await response.json();

        if (data.error) {
            container.innerHTML = `
                <div class="error-message">
                    ❌ Ошибка: ${data.error}
                </div>
            `;
            return;
        }

        const newTasks = data.tasks || [];
        const oldTasks = tasksCache[userId]?.tasks || [];
        
        // Вычисляем diff (это также запишет в историю если нужно)
        const diff = diffTasks(oldTasks, newTasks, userId);
        
        // Сохраняем в кеш
        tasksCache[userId] = {
            tasks: newTasks,
            expired_count: data.expired_count || 0,
            loadedAt: Date.now()
        };
        
        // Рендерим только если это текущий выбранный сотрудник
        if (selectedUserId === userId) {
            // Если есть изменения — используем diff-обновление
            if (diff.added.length > 0 || diff.removed.length > 0 || diff.changed.length > 0) {
                if (container.querySelector('#tasksTableBody')) {
                    updateTasksTableDiff(container, oldTasks, newTasks, diff);
                } else {
                    renderTasksTable(container, newTasks, !hasCache);
                }
            } else if (!container.querySelector('.tasks-table')) {
                // Таблицы нет — рендерим
                renderTasksTable(container, newTasks, true);
            }
        }

        // Обновляем счётчик в карточке сотрудника
        updateEmployeeTaskCount(userId, newTasks.length, data.expired_count || 0);
        
    } catch (error) {
        container.innerHTML = `
            <div class="error-message">
                ❌ Ошибка загрузки: ${error.message}
            </div>
        `;
    }
}

// Показать пустое состояние
function showEmptyState() {
    const container = document.getElementById('tasksContainer');
    const title = document.getElementById('contentTitle');
    
    title.textContent = 'Выберите сотрудника';
    
    container.innerHTML = `
        <div class="empty-state">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
            <h3>Выберите сотрудника из списка слева</h3>
            <p>Чтобы увидеть задачи, добавьте сотрудника по ID</p>
        </div>
    `;
}

// Обновить всё — с визуальным прогрессом
async function refreshAll() {
    const btn = document.querySelector('.btn-primary');
    const originalText = btn.innerHTML;
    
    // Блокируем кнопку и показываем процесс
    btn.disabled = true;
    btn.innerHTML = '⏳ Обновление...';
    
    try {
        const total = employees.length;
        let completed = 0;
        
        // Обновляем каждого сотрудника последовательно
        for (const emp of employees) {
            btn.innerHTML = `⏳ ${completed + 1}/${total}...`;
            
            // Загружаем задачи (это обновит кеш и счётчик в карточке)
            await loadTasks(emp.user_id, false);
            
            completed++;
        }
        
        // Если выбран сотрудник — обновляем его таблицу
        if (selectedUserId && tasksCache[selectedUserId]) {
            const container = document.getElementById('tasksContainer');
            renderTasksTable(container, tasksCache[selectedUserId].tasks, false);
        }
        
        btn.innerHTML = '✅ Готово!';
        setTimeout(() => {
            btn.innerHTML = originalText;
            btn.disabled = false;
        }, 1500);
        
    } catch (error) {
        btn.innerHTML = '❌ Ошибка';
        setTimeout(() => {
            btn.innerHTML = originalText;
            btn.disabled = false;
        }, 2000);
        console.error('Ошибка обновления:', error);
    }
}

// Переключатель темы
function toggleTheme() {
    const body = document.body;
    const currentTheme = body.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    body.setAttribute('data-theme', newTheme);
    const button = document.getElementById('themeToggle');
    button.textContent = newTheme === 'dark' ? '☀️ Светлая тема' : '🌙 Темная тема';
    localStorage.setItem('tasksMonitorTheme', newTheme);
}

// === ФУНКЦИИ ИСТОРИИ ===
function openHistory() {
    const modal = document.getElementById('historyModal');
    const body = document.getElementById('historyBody');
    const stats = document.getElementById('historyStats');
    
    if (taskHistory.length === 0) {
        body.innerHTML = '<div class="history-empty">📭 История пуста<br><small>Здесь будут отображаться все задачи, которые когда-либо были у вас</small></div>';
    } else {
        // Сортируем по времени (новые сверху)
        const sorted = [...taskHistory].reverse();
        
        body.innerHTML = `
            <div class="history-list">
                ${sorted.map(item => `
                    <div class="history-item">
                        <div class="history-item-header">
                            <span class="history-item-task">${item.task.task_text || '—'}</span>
                            <span class="history-item-time">${formatHistoryTime(item.time)}</span>
                        </div>
                        <div class="history-item-lead">
                            <a href="${item.task.lead_url}" target="_blank">${item.task.lead_name}</a>
                        </div>
                        <div class="history-item-task-date">
                            📅 ${item.task.date || '—'}
                        </div>
                    </div>
                `).join('')}
            </div>
        `;
        
        stats.innerHTML = `${taskHistory.length} задач в истории`;
    }
    
    modal.classList.add('active');
}

function closeHistory() {
    document.getElementById('historyModal').classList.remove('active');
}

function clearHistory() {
    if (confirm('Очистить всю историю задач?')) {
        taskHistory = [];
        saveHistory();
        closeHistory();
    }
}

function formatHistoryTime(timestamp) {
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now - date;
    
    if (diff < 60000) return 'только что';
    if (diff < 3600000) return `${Math.floor(diff / 60000)} мин назад`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)} ч назад`;
    
    return date.toLocaleDateString('ru-RU', { 
        day: 'numeric', 
        month: 'short',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// Экспорт истории в CSV
function exportHistoryCSV() {
    if (taskHistory.length === 0) {
        alert('История пуста');
        return;
    }
    
    const headers = ['Дата добавления', 'Сделка', 'Задача', 'Дата задачи', 'Ссылка'];
    const rows = taskHistory.map(item => [
        new Date(item.time).toLocaleString('ru-RU'),
        item.task.lead_name || '',
        item.task.task_text || '',
        item.task.date || '',
        item.task.lead_url || ''
    ]);
    
    const csvContent = [headers, ...rows]
        .map(row => row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(','))
        .join('\n');
    
    const blob = new Blob(['\ufeff' + csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `история_задач_${new Date().toLocaleDateString('ru-RU')}.csv`;
    link.click();
}

// === СМ1 ФУНКЦИИ ===
function selectSM1(type) {
    const userId = type === 'sm1' ? SM1_USER_ID : SM1_REWRITE_USER_ID;
    const title = type === 'sm1' ? 'СМ1' : 'СМ1 Перезапись';
    
    // Проверяем, переключаемся ли мы на другого юзера
    const isSwitching = selectedUserId !== userId;
    
    selectedUserId = userId;
    clearSelection();
    
    // Убираем active со всех карточек сотрудников
    document.querySelectorAll('.employee-card').forEach(c => c.classList.remove('active'));
    document.querySelectorAll('.btn-sm1').forEach(b => b.style.borderColor = 'var(--border-color)');
    
    // Подсвечиваем активную кнопку СМ1
    // Используем event.target, но аккуратно (если вызов программный)
    if (event && event.target) {
        event.target.style.borderColor = 'var(--accent-color)';
    }
    
    document.getElementById('contentTitle').textContent = title;
    
    // ИСПРАВЛЕНИЕ: Если есть кеш и мы переключились — рисуем сразу!
    if (isSwitching && tasksCache[userId]) {
        renderTasksFromCache(userId);
        loadTasks(userId, false); // Тихое обновление в фоне
    } else {
        // Иначе грузим с лоадером
        loadTasks(userId, true);
    }
}

// === ВЫБОР ЗАДАЧ ===
function toggleTaskSelection(taskId) {
    if (selectedTasks.has(taskId)) {
        selectedTasks.delete(taskId);
    } else {
        selectedTasks.add(taskId);
    }
    updateActionsPanel();
}

function toggleSelectAll(checkbox) {
    const checkboxes = document.querySelectorAll('.task-checkbox');
    checkboxes.forEach(cb => {
        cb.checked = checkbox.checked;
        const taskId = parseInt(cb.dataset.taskId);
        if (checkbox.checked) {
            selectedTasks.add(taskId);
        } else {
            selectedTasks.delete(taskId);
        }
    });
    updateActionsPanel();
}

function clearSelection() {
    selectedTasks.clear();
    document.querySelectorAll('.task-checkbox').forEach(cb => cb.checked = false);
    const selectAll = document.querySelector('thead input[type="checkbox"]');
    if (selectAll) selectAll.checked = false;
    updateActionsPanel();
}

function updateActionsPanel() {
    const count = selectedTasks.size;
    const countEl = document.getElementById('selectedCount');
    if (countEl) countEl.textContent = `Выбрано: ${count}`;
    
    const panel = document.getElementById('actionsPanel');
    if (panel) {
        if (count > 0) {
            panel.classList.add('has-selection');
        } else {
            panel.classList.remove('has-selection');
        }
    }
    
    const btns = ['btnToMe', 'btnToSM1', 'btnClear'];
    btns.forEach(id => {
        const btn = document.getElementById(id);
        if (btn) btn.disabled = count === 0;
    });
    
    const select = document.getElementById('selectResponsible');
    if (select) select.disabled = count === 0;
}

// === СМЕНА ОТВЕТСТВЕННОГО ===
async function reassignTasks(taskIds, responsibleUserId, responsibleName) {
    if (taskIds.length === 0) return;
    
    // Подтверждение
    const confirmed = confirm(`Сменить ответственного на "${responsibleName}" для ${taskIds.length} задач?`);
    if (!confirmed) return;
    
    try {
        const response = await fetch('/api/tasks/reassign', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                task_ids: taskIds,
                responsible_user_id: responsibleUserId
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            alert(`Успешно! Обновлено задач: ${data.count}`);
            clearSelection();
            // Перезагружаем текущую вкладку
            if (selectedUserId) {
                loadTasks(selectedUserId, true);
            }
        } else {
            alert('Ошибка: ' + (data.error || 'Неизвестная ошибка'));
        }
    } catch (e) {
        alert('Ошибка сети: ' + e.message);
    }
}

function reassignToMe() {
    const taskIds = Array.from(selectedTasks);
    reassignTasks(taskIds, MY_USER_ID, MY_USER_NAME);
}

function reassignToSM1() {
    const taskIds = Array.from(selectedTasks);
    reassignTasks(taskIds, SM1_USER_ID, 'СМ1');
}

function reassignToSelected() {
    const select = document.getElementById('selectResponsible');
    const userId = select.value;
    if (!userId) return;
    
    const name = select.options[select.selectedIndex].text;
    const taskIds = Array.from(selectedTasks);
    reassignTasks(taskIds, userId, name);
    
    select.value = ''; // Сбрасываем выбор
}

// Загрузка списка менеджеров для выпадающего списка
async function loadManagersForSelect() {
    try {
        const response = await fetch('/api/managers');
        const data = await response.json();
        
        const select = document.getElementById('selectResponsible');
        if (!select) return;
        
        select.innerHTML = '<option value="">Выбрать ответственного...</option>';
        
        let managers = [];
        
        // Формат AJAX API: {managers: {id: {id, option, active, ...}}}
        if (data.managers && typeof data.managers === 'object') {
            for (const id in data.managers) {
                const m = data.managers[id];
                if (m.active !== false) {
                    managers.push({ 
                        id: m.id || id, 
                        name: m.option || m.title || m.name || 'ID: ' + (m.id || id)
                    });
                }
            }
        }
        // Формат API v4: {_embedded: {users: [...]}}
        else if (data._embedded?.users) {
            managers = data._embedded.users.map(u => ({ id: u.id, name: u.name }));
        }
        // Массив напрямую
        else if (Array.isArray(data)) {
            managers = data.map(u => ({ id: u.id, name: u.name || u.option || 'ID: ' + u.id }));
        }
        
        console.log('Loaded managers:', managers.length);
        
        managers.sort((a, b) => (a.name || '').localeCompare(b.name || ''));
        managers.forEach(m => {
            const opt = document.createElement('option');
            opt.value = m.id;
            opt.textContent = m.name;
            select.appendChild(opt);
        });
    } catch (e) {
        console.error('Ошибка загрузки менеджеров:', e);
    }
}