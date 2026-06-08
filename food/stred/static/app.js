const API_BASE_URL = window.API_BASE_URL || 'http://127.0.0.1:8000/api/v1';
let CURRENT_USER_ROLE = 'cashier';
let USER_GROUPS = [];

document.addEventListener('DOMContentLoaded', () => {
    const todayStr = new Date().toISOString().split('T')[0];
    ['report-date', 'shift-date', 'entry-date', 'exp-date', 'sale-date', 'spoil-date'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = todayStr;
    });
    const purchaseDateInput = document.getElementById('prod-purchase-date');
    if (purchaseDateInput) purchaseDateInput.value = todayStr;
    
    checkAuthSession();
    
    // Общая безопасная установка обработчиков
    const setClick = (id, handler) => { const el = document.getElementById(id); if (el) el.addEventListener('click', handler); };
    const setChange = (id, handler) => { const el = document.getElementById(id); if (el) el.addEventListener('change', handler); };
    
    setClick('btn-login-trigger', () => toggleModal(true));
    setClick('btn-close-modal', () => toggleModal(false));
    setClick('btn-submit-login', handleLogin);
    setClick('btn-logout', handleLogout);
    setClick('btn-load-report', loadDailyReport);
    setClick('btn-admin-toggle', showAdminPanel);
    setClick('btn-back-to-dash', hideAdminPanel);
    setClick('btn-create-group', createWorkGroup);
    setClick('btn-create-base-product', createBaseProductWithEntry);
    setClick('btn-create-product-entry', createProductEntry);
    setClick('btn-create-dish', createDish);
    setClick('btn-create-employee', createEmployee);
    setClick('btn-create-shift', createEmployeeShift);
    setClick('btn-create-sale', createSale);
    setClick('btn-create-expense', createOperatingExpense);
    setClick('btn-create-spoilage', createSpoilage);
    setClick('btn-add-ingredient-row', addIngredientRowToDOM);
    setClick('btn-edit-close', () => document.getElementById('edit-modal')?.classList.add('hidden'));
    setClick('btn-edit-save', saveEdit);
    setClick('btn-refresh-table', () => reloadCurrentTab());
    setChange('admin-group-filter', () => reloadCurrentTab());
    
    initAdminTabs();
});

async function apiRequest(endpoint, options = {}) {
    const token = localStorage.getItem('accessToken');
    const headers = { 'Content-Type': 'application/json', ...options.headers };
    if (token) headers['Authorization'] = `Bearer ${token}`;
    const response = await fetch(`${API_BASE_URL}${endpoint}`, { ...options, headers });
    if (response.status === 401) {
        const refresh = localStorage.getItem('refreshToken');
        if (refresh) {
            try {
                const refreshRes = await fetch('http://127.0.0.1:8000/api/token/refresh/', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ refresh })
                });
                if (refreshRes.ok) {
                    const { access } = await refreshRes.json();
                    localStorage.setItem('accessToken', access);
                    return apiRequest(endpoint, options);
                }
            } catch(e) {}
        }
        handleLogout();
        throw new Error('Сессия истекла');
    }
    if (!response.ok) {
        const errorText = await response.text();
        throw new Error(errorText || 'Ошибка запроса');
    }
    return response.json();
}

async function checkAuthSession() {
    const token = localStorage.getItem('accessToken');
    if (!token) return showGuestUI();
    try {
        const data = await apiRequest('/me/');
        CURRENT_USER_ROLE = data.role;
        USER_GROUPS = data.groups;
        const userNameSpan = document.getElementById('user-name');
        if (userNameSpan) {
            userNameSpan.innerText = `${data.username} (${data.role === 'admin' ? 'Админ' : 'Кассир'})`;
            userNameSpan.classList.remove('hidden');
        }
        const logoutBtn = document.getElementById('btn-logout');
        if (logoutBtn) logoutBtn.classList.remove('hidden');
        const loginTrigger = document.getElementById('btn-login-trigger');
        if (loginTrigger) loginTrigger.classList.add('hidden');
        const adminBtn = document.getElementById('btn-admin-toggle');
        if (adminBtn) {
            if (CURRENT_USER_ROLE === 'admin') adminBtn.classList.remove('hidden');
            else adminBtn.classList.add('hidden');
        }
        await loadAllAdminSelectors();
    } catch (e) {
        localStorage.removeItem('accessToken');
        showGuestUI();
    }
}

function showGuestUI() {
    const userNameSpan = document.getElementById('user-name');
    if (userNameSpan) userNameSpan.classList.add('hidden');
    const logoutBtn = document.getElementById('btn-logout');
    if (logoutBtn) logoutBtn.classList.add('hidden');
    const adminBtn = document.getElementById('btn-admin-toggle');
    if (adminBtn) adminBtn.classList.add('hidden');
    const loginTrigger = document.getElementById('btn-login-trigger');
    if (loginTrigger) loginTrigger.classList.remove('hidden');
    const mainDash = document.getElementById('main-dashboard');
    if (mainDash) mainDash.style.display = 'block';
    const adminPanel = document.getElementById('admin-panel');
    if (adminPanel) adminPanel.classList.add('hidden');
}

function toggleModal(show) {
    const modal = document.getElementById('login-modal');
    if (modal) modal.classList.toggle('hidden', !show);
}

async function handleLogin() {
    const username = document.getElementById('username')?.value;
    const password = document.getElementById('password')?.value;
    if (!username || !password) return alert('Введите логин и пароль');
    try {
        const res = await fetch('http://127.0.0.1:8000/api/token/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        if (!res.ok) throw new Error();
        const { access, refresh } = await res.json();
        localStorage.setItem('accessToken', access);
        localStorage.setItem('refreshToken', refresh);
        toggleModal(false);
        checkAuthSession();
    } catch {
        alert('Неверные учетные данные');
    }
}

function handleLogout() {
    localStorage.removeItem('accessToken');
    localStorage.removeItem('refreshToken');
    window.location.reload();
}

function showAdminPanel() {
    const mainDash = document.getElementById('main-dashboard');
    if (mainDash) mainDash.style.display = 'none';
    const adminPanel = document.getElementById('admin-panel');
    if (adminPanel) adminPanel.classList.remove('hidden');
    reloadCurrentTab();
}

function hideAdminPanel() {
    const adminPanel = document.getElementById('admin-panel');
    if (adminPanel) adminPanel.classList.add('hidden');
    const mainDash = document.getElementById('main-dashboard');
    if (mainDash) mainDash.style.display = 'block';
    loadDailyReport();
}

function reloadCurrentTab() {
    const activeTab = document.querySelector('.tab-btn.active');
    if (activeTab) loadTabData(activeTab.dataset.tab);
}

async function loadAllAdminSelectors() {
    try {
        const groups = await apiRequest('/groups/');
        const groupSelectors = ['report-group', 'group-id', 'prod-group-id', 'entry-group-id', 'dish-group-id', 'emp-group-id', 'shift-group-id', 'sale-group-id', 'exp-group-id', 'spoil-group-id', 'admin-group-filter'];
        groupSelectors.forEach(id => {
            const el = document.getElementById(id);
            if (!el) return;
            el.innerHTML = '<option value="">Все точки</option>';
            (groups.results || groups).forEach(g => {
                el.innerHTML += `<option value="${g.id}">${g.name}</option>`;
            });
        });
        const products = await apiRequest('/products/');
        window.GLOBAL_PRODUCTS_LIST = products.results || products;
        const productSelectors = ['entry-base-product', 'spoil-product-id'];
        productSelectors.forEach(id => {
            const el = document.getElementById(id);
            if (!el) return;
            el.innerHTML = '<option value="">Выберите продукт...</option>';
            window.GLOBAL_PRODUCTS_LIST.forEach(p => {
                el.innerHTML += `<option value="${p.id}">${p.name}</option>`;
            });
        });
        const dishes = await apiRequest('/dishes/');
        const saleDishSel = document.getElementById('sale-dish-id');
        if (saleDishSel) {
            saleDishSel.innerHTML = '<option value="">Выберите блюдо...</option>';
            (dishes.results || dishes).forEach(d => {
                saleDishSel.innerHTML += `<option value="${d.id}">${d.name} (${d.price} ₽)</option>`;
            });
        }
        const employees = await apiRequest('/employees/');
        const shiftEmpSel = document.getElementById('shift-employee-id');
        if (shiftEmpSel) {
            shiftEmpSel.innerHTML = '<option value="">Выберите сотрудника...</option>';
            (employees.results || employees).forEach(e => {
                shiftEmpSel.innerHTML += `<option value="${e.id}">${e.name}</option>`;
            });
        }
        const users = await apiRequest('/users/');
        const empUserSel = document.getElementById('emp-user-id');
        if (empUserSel) {
            empUserSel.innerHTML = '<option value="">Не привязывать</option>';
            users.forEach(u => {
                empUserSel.innerHTML += `<option value="${u.id}">${u.username}</option>`;
            });
        }
    } catch (err) {
        console.error(err);
        alert('Ошибка загрузки справочников');
    }
}

function initAdminTabs() {
    const tabs = document.querySelectorAll('.tab-btn');
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.admin-tab-content').forEach(c => c.classList.remove('active-content'));
            tab.classList.add('active');
            const targetId = tab.dataset.tab;
            const targetDiv = document.getElementById(targetId);
            if (targetDiv) targetDiv.classList.add('active-content');
            loadTabData(targetId);
        });
    });
}

function loadTabData(tabId) {
    if (tabId === 'tab-groups') loadGroups();
    else if (tabId === 'tab-products') loadProducts();
    else if (tabId === 'tab-dishes-list') loadDishes();
    else if (tabId === 'tab-entries-list') loadEntries();
    else if (tabId === 'tab-employees-list') loadEmployees();
    else if (tabId === 'tab-shifts-list') loadShifts();
    else if (tabId === 'tab-sales-list') loadSales();
    else if (tabId === 'tab-expenses-list') loadExpenses();
    else if (tabId === 'tab-spoilage-list') loadSpoilages();
}

async function loadPaginated(endpoint, tableId, renderRowFn, paginationId, extraFilter = '') {
    const groupId = document.getElementById('admin-group-filter')?.value || '';
    let url = `${endpoint}?page=1&page_size=20`;
    if (groupId) url += `&group=${groupId}`;
    if (extraFilter) url += extraFilter;
    try {
        const data = await apiRequest(url);
        const tbody = document.querySelector(`#${tableId} tbody`);
        if (tbody) {
            tbody.innerHTML = '';
            data.results.forEach(item => tbody.innerHTML += renderRowFn(item));
        }
        const paginationDiv = document.getElementById(paginationId);
        if (paginationDiv) {
            paginationDiv.innerHTML = '';
            if (data.previous) {
                const prev = document.createElement('button');
                prev.innerText = '← Назад';
                prev.onclick = () => loadPaginatedPage(endpoint, tableId, renderRowFn, paginationId, data.previous);
                paginationDiv.appendChild(prev);
            }
            if (data.next) {
                const next = document.createElement('button');
                next.innerText = 'Вперёд →';
                next.onclick = () => loadPaginatedPage(endpoint, tableId, renderRowFn, paginationId, data.next);
                paginationDiv.appendChild(next);
            }
        }
    } catch (err) {
        console.error(err);
        const tbody = document.querySelector(`#${tableId} tbody`);
        if (tbody) tbody.innerHTML = '<tr><td colspan="10">Ошибка загрузки</td></tr>';
    }
}

async function loadPaginatedPage(endpoint, tableId, renderRowFn, paginationId, url) {
    try {
        const data = await fetch(url, { headers: { 'Authorization': `Bearer ${localStorage.getItem('accessToken')}` } }).then(r => r.json());
        const tbody = document.querySelector(`#${tableId} tbody`);
        if (tbody) {
            tbody.innerHTML = '';
            data.results.forEach(item => tbody.innerHTML += renderRowFn(item));
        }
        const paginationDiv = document.getElementById(paginationId);
        if (paginationDiv) {
            paginationDiv.innerHTML = '';
            if (data.previous) {
                const prev = document.createElement('button');
                prev.innerText = '← Назад';
                prev.onclick = () => loadPaginatedPage(endpoint, tableId, renderRowFn, paginationId, data.previous);
                paginationDiv.appendChild(prev);
            }
            if (data.next) {
                const next = document.createElement('button');
                next.innerText = 'Вперёд →';
                next.onclick = () => loadPaginatedPage(endpoint, tableId, renderRowFn, paginationId, data.next);
                paginationDiv.appendChild(next);
            }
        }
    } catch (err) {}
}

// Рендер функции
function renderGroupRow(g) { return `<tr><td>${g.id}</td><td>${g.name}</td><td><button class="btn-edit" data-id="${g.id}" data-type="group">✏️</button> <button class="btn-delete" data-id="${g.id}" data-type="group">🗑️</button></td></tr>`; }
function renderProductRow(p) { return `<tr><td>${p.id}</td><td>${p.group_name || p.group}</td><td>${p.name}</td><td>${p.default_waste_percent}%</td><td>${p.latest_cost_per_g}</td><td><button class="btn-edit" data-id="${p.id}" data-type="product">✏️</button> <button class="btn-delete" data-id="${p.id}" data-type="product">🗑️</button></td></tr>`; }
function renderDishRow(d) { return `<tr><td>${d.id}</td><td>${d.group_name || d.group}</td><td>${d.name}</td><td>${d.price}</td><td>${d.total_cost.toFixed(2)}</td><td>${d.total_weight_cooked} г</td><td><button class="btn-edit" data-id="${d.id}" data-type="dish">✏️</button> <button class="btn-delete" data-id="${d.id}" data-type="dish">🗑️</button></td></tr>`; }
function renderEntryRow(e) { return `<tr><td>${e.id}</td><td>${e.group_name || e.group}</td><td>${e.base_product_name || e.base_product}</td><td>${e.total_weight_g}</td><td>${e.total_price}</td><td>${e.cost_per_g}</td><td>${e.purchase_date}</td><td><button class="btn-edit" data-id="${e.id}" data-type="entry">✏️</button> <button class="btn-delete" data-id="${e.id}" data-type="entry">🗑️</button></td></tr>`; }
function renderEmployeeRow(emp) { return `<tr><td>${emp.id}</td><td>${emp.group_name || emp.group}</td><td>${emp.name}</td><td>${emp.position}</td><td>${emp.default_daily_rate}</td><td>${emp.total_earned || 0}</td><td><button class="btn-edit" data-id="${emp.id}" data-type="employee">✏️</button> <button class="btn-delete" data-id="${emp.id}" data-type="employee">🗑️</button></td></tr>`; }
function renderShiftRow(s) { return `<tr><td>${s.id}</td><td>${s.employee_name || s.employee}</td><td>${s.date}</td><td>${s.daily_rate}</td><td>${s.bonus}</td><td>${s.fine}</td><td>${s.total_payout}</td><td><button class="btn-edit" data-id="${s.id}" data-type="shift">✏️</button> <button class="btn-delete" data-id="${s.id}" data-type="shift">🗑️</button></td></tr>`; }
function renderSaleRow(s) { return `<tr><td>${s.id}</td><td>${s.group_name || s.group}</td><td>${s.dish_name || s.dish}</td><td>${s.quantity}</td><td>${s.price_per_unit}</td><td>${s.total_revenue}</td><td>${s.sale_date}</td><td><button class="btn-edit" data-id="${s.id}" data-type="sale">✏️</button> <button class="btn-delete" data-id="${s.id}" data-type="sale">🗑️</button></td></tr>`; }
function renderExpenseRow(ex) { return `<tr><td>${ex.id}</td><td>${ex.group_name || ex.group}</td><td>${ex.title}</td><td>${ex.amount}</td><td>${ex.expense_date}</td><td><button class="btn-edit" data-id="${ex.id}" data-type="expense">✏️</button> <button class="btn-delete" data-id="${ex.id}" data-type="expense">🗑️</button></td></tr>`; }
function renderSpoilageRow(sp) { return `<tr><td>${sp.id}</td><td>${sp.group_name || sp.group}</td><td>${sp.base_product_name || sp.base_product}</td><td>${sp.quantity_g}</td><td>${sp.lost_value}</td><td>${sp.reason}</td><td>${sp.spoilage_date}</td><td><button class="btn-edit" data-id="${sp.id}" data-type="spoilage">✏️</button> <button class="btn-delete" data-id="${sp.id}" data-type="spoilage">🗑️</button></td></tr>`; }

async function loadGroups() { await loadPaginated('/groups/', 'groups-table', renderGroupRow, 'groups-pagination'); }
async function loadProducts() { await loadPaginated('/products/', 'products-table', renderProductRow, 'products-pagination'); }
async function loadDishes() { await loadPaginated('/dishes/', 'dishes-table', renderDishRow, 'dishes-pagination'); }
async function loadEntries() { await loadPaginated('/entries/', 'entries-table', renderEntryRow, 'entries-pagination'); }
async function loadEmployees() { await loadPaginated('/employees/', 'employees-table', renderEmployeeRow, 'employees-pagination'); }
async function loadShifts() { await loadPaginated('/shifts/', 'shifts-table', renderShiftRow, 'shifts-pagination'); }
async function loadSales() { await loadPaginated('/sales/', 'sales-table', renderSaleRow, 'sales-pagination'); }
async function loadExpenses() { await loadPaginated('/expenses/', 'expenses-table', renderExpenseRow, 'expenses-pagination'); }
async function loadSpoilages() { await loadPaginated('/spoilages/', 'spoilages-table', renderSpoilageRow, 'spoilages-pagination'); }

// Обработка удаления/редактирования
document.querySelector('.admin-tabs-content-wrapper')?.addEventListener('click', async (e) => {
    if (e.target.classList.contains('btn-delete')) {
        const id = e.target.dataset.id;
        const type = e.target.dataset.type;
        if (confirm('Удалить запись?')) {
            try {
                await apiRequest(`/${type}s/${id}/`, { method: 'DELETE' });
                alert('Удалено');
                reloadCurrentTab();
            } catch (err) {
                alert('Ошибка удаления');
            }
        }
    }
    if (e.target.classList.contains('btn-edit')) {
        const id = e.target.dataset.id;
        const type = e.target.dataset.type;
        await showEditModal(type, id);
    }
});

async function showEditModal(type, id) {
    const data = await apiRequest(`/${type}s/${id}/`);
    const container = document.getElementById('edit-form-container');
    if (!container) return;
    let html = '';
    if (type === 'product') {
        html = `<label>Название:</label><input id="edit-name" value="${data.name}"><label>Отход (%):</label><input id="edit-waste" value="${data.default_waste_percent}">`;
    } else if (type === 'dish') {
        html = `<label>Название:</label><input id="edit-name" value="${data.name}"><label>Цена (₽):</label><input id="edit-price" value="${data.price}">`;
    } else if (type === 'group') {
        html = `<label>Название:</label><input id="edit-name" value="${data.name}">`;
    } else if (type === 'entry') {
        html = `<label>Вес (г):</label><input id="edit-weight" value="${data.total_weight_g}"><label>Цена (₽):</label><input id="edit-price" value="${data.total_price}"><label>Дата:</label><input id="edit-date" type="date" value="${data.purchase_date}">`;
    } else if (type === 'employee') {
        html = `<label>ФИО:</label><input id="edit-name" value="${data.name}"><label>Ставка за смену:</label><input id="edit-rate" value="${data.default_daily_rate}"><label>Должность:</label><select id="edit-position"><option value="cashier" ${data.position==='cashier'?'selected':''}>Кассир</option><option value="admin" ${data.position==='admin'?'selected':''}>Админ</option></select>`;
    } else if (type === 'shift') {
        html = `<label>Ставка дня:</label><input id="edit-rate" value="${data.daily_rate}"><label>Премия:</label><input id="edit-bonus" value="${data.bonus}"><label>Штраф:</label><input id="edit-fine" value="${data.fine}">`;
    } else if (type === 'sale') {
        html = `<label>Кол-во:</label><input id="edit-qty" value="${data.quantity}"><label>Цена за шт:</label><input id="edit-price" value="${data.price_per_unit}"><label>Дата:</label><input id="edit-date" type="date" value="${data.sale_date}">`;
    } else if (type === 'expense') {
        html = `<label>Назначение:</label><input id="edit-title" value="${data.title}"><label>Сумма:</label><input id="edit-amount" value="${data.amount}"><label>Дата:</label><input id="edit-date" type="date" value="${data.expense_date}">`;
    } else if (type === 'spoilage') {
        html = `<label>Вес (г):</label><input id="edit-qty" value="${data.quantity_g}"><label>Причина:</label><input id="edit-reason" value="${data.reason}"><label>Дата:</label><input id="edit-date" type="date" value="${data.spoilage_date}">`;
    }
    container.innerHTML = html;
    window.currentEditId = id;
    window.currentEditType = type;
    const modal = document.getElementById('edit-modal');
    if (modal) modal.classList.remove('hidden');
}

async function saveEdit() {
    const id = window.currentEditId;
    const type = window.currentEditType;
    let payload = {};
    if (type === 'product') {
        payload = { name: document.getElementById('edit-name')?.value, default_waste_percent: document.getElementById('edit-waste')?.value };
    } else if (type === 'dish') {
        payload = { name: document.getElementById('edit-name')?.value, price: document.getElementById('edit-price')?.value };
    } else if (type === 'group') {
        payload = { name: document.getElementById('edit-name')?.value };
    } else if (type === 'entry') {
        payload = { total_weight_g: document.getElementById('edit-weight')?.value, total_price: document.getElementById('edit-price')?.value, purchase_date: document.getElementById('edit-date')?.value };
    } else if (type === 'employee') {
        payload = { name: document.getElementById('edit-name')?.value, default_daily_rate: document.getElementById('edit-rate')?.value, position: document.getElementById('edit-position')?.value };
    } else if (type === 'shift') {
        payload = { daily_rate: document.getElementById('edit-rate')?.value, bonus: document.getElementById('edit-bonus')?.value, fine: document.getElementById('edit-fine')?.value };
    } else if (type === 'sale') {
        payload = { quantity: document.getElementById('edit-qty')?.value, price_per_unit: document.getElementById('edit-price')?.value, sale_date: document.getElementById('edit-date')?.value };
    } else if (type === 'expense') {
        payload = { title: document.getElementById('edit-title')?.value, amount: document.getElementById('edit-amount')?.value, expense_date: document.getElementById('edit-date')?.value };
    } else if (type === 'spoilage') {
        payload = { quantity_g: document.getElementById('edit-qty')?.value, reason: document.getElementById('edit-reason')?.value, spoilage_date: document.getElementById('edit-date')?.value };
    }
    try {
        await apiRequest(`/${type}s/${id}/`, { method: 'PATCH', body: JSON.stringify(payload) });
        alert('Сохранено');
        const modal = document.getElementById('edit-modal');
        if (modal) modal.classList.add('hidden');
        reloadCurrentTab();
    } catch (err) {
        alert('Ошибка сохранения');
    }
}

// Функции создания
async function createWorkGroup() { 
    const name = document.getElementById('group-name')?.value.trim(); 
    if (!name) return alert('Введите название'); 
    if (await sendPostRequest('/groups/', { name })) { 
        alert('Точка создана'); 
        loadAllAdminSelectors(); 
        loadGroups(); 
        const input = document.getElementById('group-name'); 
        if (input) input.value = ''; 
    } 
}

// Новая функция: создание продукта и первой поставки
async function createBaseProductWithEntry() {
    const group = document.getElementById('prod-group-id')?.value;
    const name = document.getElementById('prod-name')?.value.trim();
    const waste = document.getElementById('prod-waste-default')?.value || 0;
    const weight = document.getElementById('prod-weight')?.value;
    const totalPrice = document.getElementById('prod-price')?.value;
    const purchaseDate = document.getElementById('prod-purchase-date')?.value;
    
    if (!group || !name) return alert('Выберите точку и название продукта');
    if (!weight || !totalPrice) return alert('Укажите вес и цену поставки');
    
    try {
        // Сначала создаём продукт
        const product = await apiRequest('/products/', { 
            method: 'POST', 
            body: JSON.stringify({ group, name, default_waste_percent: waste }) 
        });
        // Затем создаём поставку для этого продукта
        await apiRequest('/entries/', {
            method: 'POST',
            body: JSON.stringify({
                group,
                base_product: product.id,
                total_weight_g: weight,
                total_price: totalPrice,
                purchase_date: purchaseDate
            })
        });
        alert('Продукт и поставка добавлены');
        loadAllAdminSelectors();
        loadProducts();
        // Очистка формы
        document.getElementById('prod-name').value = '';
        document.getElementById('prod-weight').value = '1000';
        document.getElementById('prod-price').value = '';
    } catch (err) {
        alert('Ошибка: ' + err.message);
    }
}

async function createProductEntry() {
    const group = document.getElementById('entry-group-id')?.value;
    const base_product = document.getElementById('entry-base-product')?.value;
    const weight = document.getElementById('entry-weight')?.value;
    const totalPrice = document.getElementById('entry-price')?.value;
    const date = document.getElementById('entry-date')?.value;
    if (!group || !base_product || !weight || !totalPrice) return alert('Заполните все поля');
    if (await sendPostRequest('/entries/', { group, base_product, total_weight_g: weight, total_price: totalPrice, purchase_date: date })) {
        alert('Поставка добавлена');
        loadAllAdminSelectors();
        loadEntries();
    }
}

async function createDish() {
    const group = document.getElementById('dish-group-id')?.value;
    const name = document.getElementById('dish-name')?.value.trim();
    const price = document.getElementById('dish-price')?.value;
    if (!group || !name || !price) return alert('Заполните название и цену');
    const ingredients = [];
    document.querySelectorAll('.ingredient-item-row').forEach(row => {
        const base_product = row.querySelector('.ing-base-product')?.value;
        const raw = row.querySelector('.ing-weight-raw')?.value;
        const cooked = row.querySelector('.ing-weight-cooked')?.value;
        if (base_product && raw && cooked) ingredients.push({ base_product: parseInt(base_product), weight_raw_g: parseFloat(raw), weight_cooked_g: parseFloat(cooked) });
    });
    const payload = { group: parseInt(group), name, price: parseFloat(price), ingredients };
    if (await sendPostRequest('/dishes/', payload)) {
        alert('Блюдо создано');
        document.getElementById('dish-name').value = '';
        document.getElementById('dish-price').value = '';
        const container = document.getElementById('ingredients-rows-container');
        if (container) container.innerHTML = '';
        loadAllAdminSelectors();
        loadDishes();
    }
}

async function createEmployee() {
    const group = document.getElementById('emp-group-id')?.value;
    const name = document.getElementById('emp-name')?.value.trim();
    const pos = document.getElementById('emp-position')?.value;
    const rate = document.getElementById('emp-rate')?.value;
    const userId = document.getElementById('emp-user-id')?.value;
    if (!group || !name || !rate) return alert('Заполните обязательные поля');
    const payload = { group, name, position: pos, default_daily_rate: rate };
    if (userId) payload.user_id = userId;
    if (await sendPostRequest('/employees/', payload)) {
        alert('Сотрудник добавлен');
        loadAllAdminSelectors();
        loadEmployees();
        document.getElementById('emp-name').value = '';
    }
}

async function createEmployeeShift() {
    const group = document.getElementById('shift-group-id')?.value;
    const employee = document.getElementById('shift-employee-id')?.value;
    const rate = document.getElementById('shift-rate')?.value;
    const bonus = document.getElementById('shift-bonus')?.value || 0;
    const fine = document.getElementById('shift-fine')?.value || 0;
    const date = document.getElementById('shift-date')?.value;
    if (!group || !employee || !rate) return alert('Заполните поля');
    if (await sendPostRequest('/shifts/', { group, employee, daily_rate: rate, bonus, fine, date })) {
        alert('Смена добавлена');
        loadShifts();
    }
}

async function createSale() {
    const group = document.getElementById('sale-group-id')?.value;
    const dish = document.getElementById('sale-dish-id')?.value;
    const qty = document.getElementById('sale-qty')?.value;
    const price = document.getElementById('sale-price-unit')?.value;
    const date = document.getElementById('sale-date')?.value;
    if (!group || !dish || !qty || !price) return alert('Заполните поля');
    if (await sendPostRequest('/sales/', { group, dish, quantity: qty, price_per_unit: price, sale_date: date })) {
        alert('Продажа зафиксирована');
        loadSales();
    }
}

async function createOperatingExpense() {
    const group = document.getElementById('exp-group-id')?.value;
    const title = document.getElementById('exp-title')?.value.trim();
    const amount = document.getElementById('exp-amount')?.value;
    const date = document.getElementById('exp-date')?.value;
    if (!group || !title || !amount) return alert('Заполните поля');
    if (await sendPostRequest('/expenses/', { group, title, amount, expense_date: date })) {
        alert('Расход добавлен');
        loadExpenses();
    }
}

async function createSpoilage() {
    const group = document.getElementById('spoil-group-id')?.value;
    const base_product = document.getElementById('spoil-product-id')?.value;
    const qty = document.getElementById('spoil-qty')?.value;
    const reason = document.getElementById('spoil-reason')?.value.trim();
    const date = document.getElementById('spoil-date')?.value;
    if (!group || !base_product || !qty || !reason) return alert('Заполните поля');
    if (await sendPostRequest('/spoilages/', { group, base_product, quantity_g: qty, reason, spoilage_date: date })) {
        alert('Списание добавлено');
        loadSpoilages();
    }
}

async function sendPostRequest(endpoint, payload) { 
    try { 
        return await apiRequest(endpoint, { method: 'POST', body: JSON.stringify(payload) }); 
    } catch (err) { 
        alert(`Ошибка: ${err.message}`); 
        return null; 
    } 
}

function addIngredientRowToDOM() { 
    const container = document.getElementById('ingredients-rows-container'); 
    if (!container) return; 
    const rowId = `ing-row-${Date.now()}`; 
    let opts = '<option value="">Выберите продукт</option>'; 
    if (window.GLOBAL_PRODUCTS_LIST) window.GLOBAL_PRODUCTS_LIST.forEach(p => opts += `<option value="${p.id}">${p.name}</option>`); 
    container.insertAdjacentHTML('beforeend', `<div class="admin-form-row ingredient-item-row" id="${rowId}" style="margin-top:8px;"><select class="input-glass ing-base-product">${opts}</select><input type="number" class="input-glass ing-weight-raw" step="0.01" placeholder="Вес брутто (г)"><input type="number" class="input-glass ing-weight-cooked" step="0.01" placeholder="Вес нетто (г)"><button type="button" class="btn-glass btn-danger" onclick="document.getElementById('${rowId}').remove()">❌</button></div>`); 
}

async function loadDailyReport() {
    const date = document.getElementById('report-date')?.value;
    const group = document.getElementById('report-group')?.value;
    let url = `/reports/daily/?date=${date}`;
    if (group) url += `&group=${group}`;
    try {
        const data = await apiRequest(url);
        const setText = (id, val) => { const el = document.getElementById(id); if (el) el.innerText = val; };
        setText('metric-revenue', `${data.total_revenue.toFixed(2)} ₽`);
        setText('metric-foodcost', `${data.total_food_cost.toFixed(2)} ₽`);
        setText('metric-salary', `${data.total_salary_expense.toFixed(2)} ₽`);
        setText('metric-expenses', `${data.operating_expenses.toFixed(2)} ₽`);
        setText('metric-spoilage', `${data.spoilage_losses.toFixed(2)} ₽`);
        setText('metric-profit', `${data.net_profit.toFixed(2)} ₽`);
        const profitCard = document.getElementById('profit-card');
        if (profitCard) profitCard.className = data.net_profit >= 0 ? 'glass-panel metric-card highlight-profit' : 'glass-panel metric-card highlight-loss';
        const detailsDiv = document.getElementById('report-details');
        if (detailsDiv) {
            if ((data.details_sales && data.details_sales.length) || (data.details_spoilage && data.details_spoilage.length)) {
                detailsDiv.classList.remove('hidden');
                const salesTbody = document.querySelector('#table-sales tbody');
                if (salesTbody) {
                    salesTbody.innerHTML = '';
                    data.details_sales.forEach(s => salesTbody.innerHTML += `<tr><td>${s.name}</td><td>${s.qty}</td><td>${s.rev.toFixed(2)} ₽</td></tr>`);
                }
                const spoilTbody = document.querySelector('#table-spoilage tbody');
                if (spoilTbody) {
                    spoilTbody.innerHTML = '';
                    data.details_spoilage.forEach(sp => spoilTbody.innerHTML += `<tr><td>${sp.name}</td><td>${sp.qty.toFixed(0)} г</td><td>${sp.lost.toFixed(2)} ₽</td></tr>`);
                }
            } else {
                detailsDiv.classList.add('hidden');
            }
        }
    } catch (err) {
        alert('Ошибка загрузки отчёта');
    }
}