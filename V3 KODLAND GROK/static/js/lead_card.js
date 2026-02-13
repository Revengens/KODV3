/* 
 * 🧠 Logic for Lead Card
 * Вынесено из HTML для чистоты кода
 */

let currentLeadId = null,
    currentContactId = null,
    currentPipelineId = null,
    leadData = null,
    currentUser = null,
    currentTags = [],
    pipelines = null,
    managers = null,
    allTags = [];

let viewDate = new Date(),
    selectedDateValue = null,
    selectedHour = null,
    selectedMinute = null,
    confirmCallback = null;

const months = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь'];

// Получаем lead_id из URL параметра
const urlParams = new URLSearchParams(window.location.search);
const leadIdFromUrl = urlParams.get('lead_id');

// Автозагрузка при открытии
window.onload = async () => {
    // === ДОБАВЛЕНО: Проверка темы ===
    const savedTheme = localStorage.getItem('tasksMonitorTheme');
    if (savedTheme === 'light') {
        document.body.setAttribute('data-theme', 'light');
    }
    // ================================

    if (!leadIdFromUrl) {
        showError('Не указан ID сделки');
        return;
    }
    await Promise.all([
        loadDictionaries(),
        loadLeadData(leadIdFromUrl)
    ]);
    if (leadData) {
        populateCard(leadData);
        document.getElementById('loadingContainer').style.display = 'none';
        document.getElementById('leadCard').classList.add('active');
    }
};

async function loadDictionaries() {
    try {
        const [pR, mR, uR, tR] = await Promise.all([
            fetch('/api/pipelines'),
            fetch('/api/managers'),
            fetch('/api/current_user'),
            fetch('/api/tags')
        ]);
        if (pR.ok) pipelines = await pR.json();
        if (mR.ok) managers = await mR.json();
        if (uR.ok) currentUser = await uR.json();
        if (tR.ok) {
            const data = await tR.json();
            allTags = data.tags || [];
        }
    } catch (e) {
        console.error(e);
    }
}

function showConfirm(t, txt, icon, cb) {
    document.getElementById('confirmTitle').textContent = t;
    document.getElementById('confirmText').textContent = txt;
    document.getElementById('confirmIcon').textContent = icon;
    confirmCallback = cb;
    document.getElementById('confirmModal').classList.add('active');
}

function closeConfirm() {
    document.getElementById('confirmModal').classList.remove('active');
    confirmCallback = null;
}
document.getElementById('confirmAction').onclick = () => {
    if (confirmCallback) confirmCallback();
    closeConfirm();
};

async function loadLeadData(leadId) {
    currentLeadId = leadId;
    try {
        const resp = await fetch(`/api/lead/${leadId}`);
        const data = await resp.json();
        if (data.error) {
            showError(data.error);
            return;
        }
        leadData = data;
        currentContactId = data.contact?.id || null;
        currentPipelineId = data.lead?.pipeline_id || null;
    } catch (e) {
        showError('Ошибка: ' + e.message);
    }
}

function showError(msg) {
    const el = document.getElementById('errorMsg');
    el.textContent = msg;
    el.style.display = 'block';
}

// Закрытие карточки — отправляем сообщение родителю
function closeCard() {
    if (window.parent !== window) {
        window.parent.postMessage('closeLeadCard', '*');
    } else {
        window.close();
    }
}

async function populateCard(data) {
    const lead = data.lead,
        contact = data.contact,
        notes = data.notes || [];
    document.getElementById('leadName').value = lead.name || '';
    document.getElementById('openAmoBtn').onclick = () => window.open(`https://kodland.amocrm.ru/leads/detail/${currentLeadId}`, '_blank');
    await populateStatuses(lead.pipeline_id, lead.status_id);
    currentTags = lead._embedded?.tags || [];
    populateTags(currentTags);
    const cf = lead.custom_fields_values || [];
    setFieldValue('childName', getCustomField(cf, 307273));
    setFieldValue('childLastName', getCustomField(cf, 307275));
    setFieldValue('childAge', getCustomField(cf, 307399));
    const hasWa = getCustomField(cf, 1300688);
    const toggle = document.getElementById('whatsappToggle'),
        label = document.getElementById('whatsappLabel');
    if (hasWa === 'Да' || hasWa === '(Yes) Да') {
        toggle.classList.add('active');
        label.textContent = 'Да';
    } else {
        toggle.classList.remove('active');
        label.textContent = 'Нет';
    }
    const mkDt = getCustomField(cf, 1299602);
    if (mkDt) {
        const dt = new Date(mkDt * 1000);
        selectedDateValue = dt;
        selectedHour = dt.getHours();
        selectedMinute = dt.getMinutes();
        document.getElementById('selectedDate').textContent = formatDate(dt);
        document.getElementById('selectedTime').textContent = `${selectedHour.toString().padStart(2,'0')}:${selectedMinute.toString().padStart(2,'0')}`;
    }
    if (contact) {
        document.getElementById('contactName').value = contact.name || '';
        populatePhones(getContactMultifield(contact, 306207));
        populateEmails(getContactMultifield(contact, 306209));
    } else {
        populatePhones([]);
        populateEmails([]);
    }
    await populateManagers(lead.responsible_user_id);
    await populateCustomSelect('mkArea', 320185, getCustomFieldEnumId(cf, 320185));
    await populateCustomSelect('mskDiff', 1283914, getCustomFieldEnumId(cf, 1283914));
    await populateCustomSelect('nonAttendanceReason', 1307032, getCustomFieldEnumId(cf, 1307032));
    await populateCustomSelect('rejectReason', 716874, getCustomFieldEnumId(cf, 716874));
    populateAutobooking(getCustomFieldEnumId(cf, 1307956));
    populateNotes(notes);
}

function getCustomField(f, id) {
    const x = f.find(x => x.field_id === id);
    return x?.values?.[0]?.value || null;
}

function getCustomFieldEnumId(f, id) {
    const x = f.find(x => x.field_id === id);
    return x?.values?.[0]?.enum_id || null;
}

function getContactMultifield(c, id) {
    return c.custom_fields_values?.find(x => x.field_id === id)?.values || [];
}

function setFieldValue(id, v) {
    const el = document.getElementById(id);
    if (el) el.value = v || '';
}

function formatDate(d) {
    return `${d.getDate()} ${months[d.getMonth()].toLowerCase()} ${d.getFullYear()}`;
}

async function saveSelectImmediately(sel) {
    const data = {
        pipeline_id: currentPipelineId,
        custom_fields: {}
    };
    data.custom_fields[sel.dataset.fieldId] = sel.value;
    try {
        const r = await fetch(`/api/lead/${currentLeadId}/update`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        showSaveIndicator(r.ok ? 'Сохранено' : 'Ошибка', !r.ok);
    } catch (e) {
        showSaveIndicator('Ошибка сети', true);
    }
}
async function saveFieldImmediately(f) {
    const data = {
        pipeline_id: currentPipelineId
    };
    if (f === 'status') data.status_id = document.getElementById('statusSelect').value;
    else if (f === 'responsible') data.responsible_user_id = document.getElementById('responsibleUser').value;
    try {
        const r = await fetch(`/api/lead/${currentLeadId}/update`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        showSaveIndicator(r.ok ? 'Сохранено' : 'Ошибка', !r.ok);
    } catch (e) {
        showSaveIndicator('Ошибка сети', true);
    }
}

async function populateStatuses(pId, sId) {
    const sel = document.getElementById('statusSelect');
    sel.innerHTML = '';
    if (!pipelines) await loadDictionaries();
    const p = pipelines?._embedded?.pipelines?.find(x => x.id === pId);
    p?._embedded?.statuses?.forEach(s => {
        const o = document.createElement('option');
        o.value = s.id;
        o.textContent = s.name;
        o.selected = s.id === sId;
        sel.appendChild(o);
    });
}

function populateTags(tags) {
    const c = document.getElementById('tagsContainer');
    c.innerHTML = '';
    tags.forEach(t => {
        const s = document.createElement('span');
        s.className = 'tag';
        s.dataset.id = t.id;
        s.innerHTML = `${t.name} <span class="tag-remove" onclick="removeTag(${t.id})">×</span>`;
        c.appendChild(s);
    });
}
async function removeTag(id) {
    currentTags = currentTags.filter(t => t.id !== id);
    populateTags(currentTags);
    await saveTags();
}

function showTagDropdown() {
    filterTags('');
    document.getElementById('tagDropdown').classList.add('active');
}

function filterTags(query) {
    const dropdown = document.getElementById('tagDropdown');
    const q = query.toLowerCase().trim();
    const existingIds = currentTags.map(t => t.id);
    let filtered = allTags.filter(t => !existingIds.includes(t.id));
    if (q) filtered = filtered.filter(t => t.name.toLowerCase().includes(q));
    if (filtered.length > 0) {
        dropdown.innerHTML = filtered.slice(0, 20).map(t =>
            `<div class="tag-option" onclick="addTag(${t.id},'${t.name.replace(/'/g,"\\'")}')">
                        <span class="tag-option-name">${t.name}</span>
                        <span class="tag-option-count">${t.total||0}</span>
                    </div>`
        ).join('');
    } else {
        dropdown.innerHTML = '<div class="tag-dropdown-empty">Не найдено</div>';
    }
}

async function addTag(id, name) {
    currentTags.push({
        id: id,
        name: name
    });
    populateTags(currentTags);
    document.getElementById('tagSearchInput').value = '';
    document.getElementById('tagDropdown').classList.remove('active');
    await saveTags();
}

async function saveTags() {
    try {
        const r = await fetch(`/api/lead/${currentLeadId}/tags`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                tags: currentTags
            })
        });
        showSaveIndicator(r.ok ? 'Теги сохранены' : 'Ошибка', !r.ok);
    } catch (e) {
        showSaveIndicator('Ошибка сети', true);
    }
}

function populatePhones(phones) {
    const c = document.getElementById('phonesContainer');
    c.innerHTML = '';
    if (!phones.length) addPhoneRow(c, '');
    else phones.forEach(p => addPhoneRow(c, p.value));
}

function addPhoneRow(c, v) {
    const r = document.createElement('div');
    r.className = 'contact-row';
    r.innerHTML = `<input type="text" class="field-value copyable" value="${v||''}" onclick="copyField(this)" placeholder="+7..."><button class="remove-btn" onclick="confirmRemoveRow(this,'телефон')">🗑</button>`;
    c.appendChild(r);
}

function addPhone() {
    addPhoneRow(document.getElementById('phonesContainer'), '');
}

function populateEmails(emails) {
    const c = document.getElementById('emailsContainer');
    c.innerHTML = '';
    if (!emails.length) addEmailRow(c, '');
    else emails.forEach(e => addEmailRow(c, e.value));
}

function addEmailRow(c, v) {
    const r = document.createElement('div');
    r.className = 'contact-row';
    r.innerHTML = `<input type="email" class="field-value copyable" value="${v||''}" onclick="copyField(this)" placeholder="email@..."><button class="remove-btn" onclick="confirmRemoveRow(this,'email')">🗑</button>`;
    c.appendChild(r);
}

function addEmail() {
    addEmailRow(document.getElementById('emailsContainer'), '');
}

function confirmRemoveRow(btn, type) {
    const inp = btn.parentElement.querySelector('input');
    if (!inp.value) {
        removeRowActual(btn);
        return;
    }
    showConfirm(`Удалить ${type}?`, `"${inp.value}" будет удалён`, '🗑️', () => removeRowActual(btn));
}

function removeRowActual(btn) {
    const c = btn.parentElement.parentElement;
    if (c.children.length > 1) btn.parentElement.remove();
    else btn.parentElement.querySelector('input').value = '';
}

function copyField(inp) {
    if (!inp.value) return;
    navigator.clipboard.writeText(inp.value);
    inp.classList.add('copied');
    showToast('Скопировано!');
    setTimeout(() => inp.classList.remove('copied'), 1500);
}

function showToast(msg) {
    const t = document.getElementById('copyToast');
    t.textContent = msg;
    t.classList.add('show');
    setTimeout(() => t.classList.remove('show'), 2000);
}

async function toggleWhatsapp() {
    const t = document.getElementById('whatsappToggle'),
        l = document.getElementById('whatsappLabel');
    t.classList.toggle('active');
    const a = t.classList.contains('active');
    l.textContent = a ? 'Да' : 'Нет';
    try {
        const r = await fetch(`/api/lead/${currentLeadId}/update`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                pipeline_id: currentPipelineId,
                custom_fields: {
                    '1300688': a ? '1353868' : '1353870'
                }
            })
        });
        showSaveIndicator(r.ok ? 'Сохранено' : 'Ошибка', !r.ok);
    } catch (e) {
        showSaveIndicator('Ошибка сети', true);
    }
}

async function populateManagers(curId) {
    const sel = document.getElementById('responsibleUser');
    sel.innerHTML = '<option>— Загрузка... —</option>';
    if (!managers) await loadDictionaries();
    sel.innerHTML = '';
    let list = [];
    if (managers?.managers) {
        const m = managers.managers;
        for (const id in m) {
            const u = m[id];
            if (u.active) list.push({
                id: u.id,
                name: u.option || u.title || 'ID: ' + u.id
            });
        }
    } else if (managers?._embedded?.users) list = managers._embedded.users.map(u => ({
        id: u.id,
        name: u.name
    }));
    list.sort((a, b) => a.name.localeCompare(b.name));
    list.forEach(u => {
        const o = document.createElement('option');
        o.value = u.id;
        o.textContent = u.name;
        o.selected = String(u.id) === String(curId);
        sel.appendChild(o);
    });
}

function populateAutobooking(enumId) {
    const s = document.getElementById('autobookingConfirm');
    s.innerHTML = '<option value="">— Не выбрано —</option>';
    if (currentUser) {
        const o = document.createElement('option');
        o.value = enumId || '';
        o.textContent = 'М1 Иванова Алина';
        o.selected = !!enumId;
        s.appendChild(o);
    }
}

async function populateCustomSelect(selId, fieldId, enumId) {
    const sel = document.getElementById(selId);
    sel.innerHTML = '<option>— Загрузка... —</option>';
    try {
        const r = await fetch(`/api/custom_field/${fieldId}`);
        if (!r.ok) {
            sel.innerHTML = '<option>— Ошибка —</option>';
            return;
        }
        const d = await r.json();
        sel.innerHTML = '<option value="">— Не выбрано —</option>';
        (d.enums || []).forEach(e => {
            const o = document.createElement('option');
            o.value = e.id;
            o.textContent = e.value;
            o.selected = e.id === enumId;
            sel.appendChild(o);
        });
    } catch (e) {
        sel.innerHTML = '<option>— Ошибка —</option>';
    }
}

function populateNotes(notes) {
    const c = document.getElementById('notesList');
    c.innerHTML = '';
    notes.sort((a, b) => (b.pinned ? 1 : 0) - (a.pinned ? 1 : 0) || b.created_at - a.created_at);
    notes.forEach(n => {
        if (n.note_type !== 'common') return;
        const txt = n.params?.text || '',
            dt = new Date(n.created_at * 1000),
            pin = n.pinned || false;
        const d = document.createElement('div');
        d.className = `note-item ${pin?'pinned':''}`;
        d.dataset.id = n.id;
        d.innerHTML = `<div class="note-text">${escapeHtml(txt)}</div><div class="note-meta">${formatNoteDate(dt)}</div><div class="note-actions"><button class="note-action-btn ${pin?'pinned':''}" onclick="togglePin(this,${n.id})">📌</button><button class="note-action-btn" onclick="editNoteUI(this)">✏️</button><button class="note-action-btn delete" onclick="deleteNoteUI(this,${n.id})">🗑</button></div>`;
        c.appendChild(d);
    });
}

function escapeHtml(t) {
    const d = document.createElement('div');
    d.textContent = t;
    return d.innerHTML;
}

function formatNoteDate(d) {
    const now = new Date(),
        t = `${d.getHours().toString().padStart(2,'0')}:${d.getMinutes().toString().padStart(2,'0')}`;
    return d.toDateString() === now.toDateString() ? `Сегодня ${t}` : `${d.getDate()}.${(d.getMonth()+1).toString().padStart(2,'0')} ${t}`;
}

async function addNote() {
    const inp = document.getElementById('noteInput'),
        txt = inp.value.trim();
    if (!txt) return;
    try {
        const r = await fetch(`/api/lead/${currentLeadId}/note`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                text: txt
            })
        });
        if (r.ok) {
            const res = await r.json();
            inp.value = '';
            const c = document.getElementById('notesList'),
                d = document.createElement('div');
            d.className = 'note-item';
            d.dataset.id = res.response?.note?.id || '';
            d.innerHTML = `<div class="note-text">${escapeHtml(txt)}</div><div class="note-meta">Сейчас</div><div class="note-actions"><button class="note-action-btn" onclick="togglePin(this,${res.response?.note?.id})">📌</button><button class="note-action-btn" onclick="editNoteUI(this)">✏️</button><button class="note-action-btn delete" onclick="deleteNoteUI(this,${res.response?.note?.id})">🗑</button></div>`;
            c.insertBefore(d, c.firstChild);
            showSaveIndicator('Добавлено');
        }
    } catch (e) {
        showSaveIndicator('Ошибка', true);
    }
}

function deleteNoteUI(btn, id) {
    const item = btn.closest('.note-item'),
        txt = item.querySelector('.note-text').textContent;
    showConfirm('Удалить?', txt.length > 50 ? txt.slice(0, 50) + '...' : txt, '🗑️', async () => {
        try {
            const r = await fetch(`/api/note/${id}/delete`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    lead_id: currentLeadId
                })
            });
            if (r.ok) {
                item.remove();
                showSaveIndicator('Удалено');
            }
        } catch (e) {
            showSaveIndicator('Ошибка', true);
        }
    });
}
async function editNoteUI(btn) {
    const item = btn.closest('.note-item'),
        txt = item.querySelector('.note-text');
    if (txt.contentEditable === 'true') {
        txt.contentEditable = 'false';
        txt.classList.remove('editing');
        btn.textContent = '✏️';
        const id = item.dataset.id;
        if (id) {
            try {
                const r = await fetch(`/api/note/${id}/edit`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        lead_id: currentLeadId,
                        text: txt.textContent
                    })
                });
                showSaveIndicator(r.ok ? 'Обновлено' : 'Ошибка', !r.ok);
            } catch (e) {
                showSaveIndicator('Ошибка сети', true);
            }
        }
    } else {
        txt.contentEditable = 'true';
        txt.classList.add('editing');
        txt.focus();
        btn.textContent = '💾';
    }
}
async function togglePin(btn, id) {
    const item = btn.closest('.note-item'),
        isPinned = item.classList.contains('pinned');
    try {
        const r = await fetch(`/api/note/${id}/pin`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                pinned: !isPinned
            })
        });
        if (r.ok) {
            item.classList.toggle('pinned');
            btn.classList.toggle('pinned');
            showSaveIndicator(isPinned ? 'Откреплено' : 'Закреплено');
        }
    } catch (e) {
        showSaveIndicator('Ошибка', true);
    }
}

function toggleCalendar() {
    document.getElementById('calendarPopup').classList.toggle('active');
    renderCalendar();
}

function renderCalendar() {
    document.getElementById('calendarMonth').textContent = `${months[viewDate.getMonth()]} ${viewDate.getFullYear()}`;
    const daysEl = document.getElementById('calendarDays'),
        firstDay = new Date(viewDate.getFullYear(), viewDate.getMonth(), 1),
        lastDay = new Date(viewDate.getFullYear(), viewDate.getMonth() + 1, 0);
    let startDay = firstDay.getDay() - 1;
    if (startDay < 0) startDay = 6;
    let html = '';
    const prevLast = new Date(viewDate.getFullYear(), viewDate.getMonth(), 0);
    for (let i = startDay - 1; i >= 0; i--) html += `<div class="calendar-day other-month">${prevLast.getDate()-i}</div>`;
    for (let i = 1; i <= lastDay.getDate(); i++) {
        const isSelected = selectedDateValue && selectedDateValue.getDate() === i && selectedDateValue.getMonth() === viewDate.getMonth() && selectedDateValue.getFullYear() === viewDate.getFullYear();
        html += `<div class="calendar-day ${isSelected?'selected':''}" onclick="selectDate(${i})">${i}</div>`;
    }
    daysEl.innerHTML = html;
}

function prevMonth() {
    viewDate.setMonth(viewDate.getMonth() - 1);
    renderCalendar();
}

function nextMonth() {
    viewDate.setMonth(viewDate.getMonth() + 1);
    renderCalendar();
}

function selectDate(day) {
    selectedDateValue = new Date(viewDate.getFullYear(), viewDate.getMonth(), day);
    document.getElementById('selectedDate').textContent = formatDate(selectedDateValue);
    document.getElementById('calendarPopup').classList.remove('active');
}

function toggleTimePicker() {
    document.getElementById('timePopup').classList.toggle('active');
    renderTimePicker();
}

function renderTimePicker() {
    let h = '';
    for (let i = 0; i < 24; i++) h += `<div class="time-option ${i===selectedHour?'selected':''}" onclick="selectHour(${i})">${i.toString().padStart(2,'0')}</div>`;
    document.getElementById('hoursColumn').innerHTML = h;
    let m = '';
    for (let i = 0; i < 60; i += 5) m += `<div class="time-option ${i===selectedMinute?'selected':''}" onclick="selectMinute(${i})">${i.toString().padStart(2,'0')}</div>`;
    document.getElementById('minutesColumn').innerHTML = m;
}

function selectHour(h) {
    selectedHour = h;
    updateTimeDisplay();
    renderTimePicker();
}

function selectMinute(m) {
    selectedMinute = m;
    updateTimeDisplay();
    document.getElementById('timePopup').classList.remove('active');
}

function updateTimeDisplay() {
    if (selectedHour !== null) document.getElementById('selectedTime').textContent = `${selectedHour.toString().padStart(2,'0')}:${(selectedMinute||0).toString().padStart(2,'0')}`;
}

async function saveChanges() {
    const data = {
        name: document.getElementById('leadName').value,
        pipeline_id: currentPipelineId,
        custom_fields: {
            '307273': document.getElementById('childName').value,
            '307275': document.getElementById('childLastName').value,
            '307399': document.getElementById('childAge').value
        }
    };
    if (selectedDateValue && selectedHour !== null) {
        const dt = new Date(selectedDateValue);
        dt.setHours(selectedHour, selectedMinute || 0, 0, 0);
        data.custom_fields['1299602'] = Math.floor(dt.getTime() / 1000);
    }
    try {
        const r = await fetch(`/api/lead/${currentLeadId}/update`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        showSaveIndicator(r.ok ? 'Сохранено!' : 'Ошибка', !r.ok);
    } catch (e) {
        showSaveIndicator('Ошибка сети', true);
    }
    if (currentContactId) await saveContact();
}
async function saveContact() {
    const phones = [],
        emails = [];
    document.querySelectorAll('#phonesContainer input').forEach(inp => {
        if (inp.value) phones.push({
            value: inp.value,
            enum_id: 602721
        });
    });
    document.querySelectorAll('#emailsContainer input').forEach(inp => {
        if (inp.value) emails.push({
            value: inp.value,
            enum_id: 602733
        });
    });
    try {
        await fetch(`/api/contact/${currentContactId}/update`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                lead_id: currentLeadId,
                first_name: document.getElementById('contactName').value,
                phones,
                emails
            })
        });
    } catch (e) {
        console.error(e);
    }
}

function showSaveIndicator(msg, isError = false) {
    const el = document.getElementById('saveIndicator');
    el.textContent = msg;
    el.classList.toggle('error', isError);
    el.classList.add('show');
    setTimeout(() => el.classList.remove('show'), 2500);
}

document.addEventListener('click', e => {
    if (!e.target.closest('#datePicker')) document.getElementById('calendarPopup').classList.remove('active');
    if (!e.target.closest('#timePicker')) document.getElementById('timePopup').classList.remove('active');
    if (!e.target.closest('.tag-autocomplete')) document.getElementById('tagDropdown').classList.remove('active');
});