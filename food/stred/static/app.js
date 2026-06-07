document.addEventListener('DOMContentLoaded', () => {
    // Установка текущей даты по умолчанию во все дата-инпуты
    const todayStr = new Date().toISOString().split('T')[0];
    ['report-date', 'shift-date', 'entry-date', 'exp-date', 'sale-date', 'spoil-date'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = todayStr;
    });

    checkAuthSession();

    // Слушатели модального окна и авторизации
    document.getElementById('btn-login-trigger').addEventListener('click', toggleModal);
    document.getElementById('btn-close-modal').addEventListener('click', toggleModal);
    document.getElementById('btn-submit-login').addEventListener('click', handleLogin);
    document.getElementById('btn-logout').addEventListener('click', handleLogout);
    document.getElementById('btn-load-report').addEventListener('click', loadDailyReport);

    // Переключение между Главным Дашбордом и Админ-Панелью
    document.getElementById('btn-admin-toggle').addEventListener('click', showAdminPanel);
    document.getElementById('btn-back-to-dash').addEventListener('click', hideAdminPanel);

    // Инициализация работы вкладок (Tabs) внутри админки
    initAdminTabs();

    // Привязка обработчиков создания объектов (Фронтенд-Админка)
    document.getElementById('btn-create-group').addEventListener('click', createWorkGroup);
    document.getElementById('btn-register-user').addEventListener('click', registerNewUser);
    document.getElementById('btn-create-employee').addEventListener('click', createEmployee);
    document.getElementById('btn-create-shift').addEventListener('click', createWorkShift);
    document.getElementById('btn-create-product').addEventListener('click', createProduct);
    document.getElementById('btn-create-entry').addEventListener('click', createProductEntry);
    document.getElementById('btn-create-dish').addEventListener('click', createDish);
    document.getElementById('btn-create-sale').addEventListener('click', createManualSale);
    document.getElementById('btn-create-expense').addEventListener('click', createOperatingExpense);
    document.getElementById('btn-create-spoilage').addEventListener('click', createSpoilage);
});

// Переключение видимости окон
function toggleModal() {
    const modal = document.getElementById('login-modal');
    if (modal) {
        modal.classList.toggle('hidden');
    }
    const usernameEl = document.getElementById('username');
    const passwordEl = document.getElementById('password');
    if (usernameEl) usernameEl.value = '';
    if (passwordEl) passwordEl.value = '';
}

function showAdminPanel() {
    document.getElementById('main-dashboard-view').classList.add('hidden');
    document.getElementById('admin-dashboard-view').classList.remove('hidden');
    // Обновляем связанные справочники при открытии
    loadSystemUsers();
    loadAllAdminSelectors();
}

function hideAdminPanel() {
    document.getElementById('admin-dashboard-view').classList.add('hidden');
    document.getElementById('main-dashboard-view').classList.remove('hidden');
}

// Логика переключения горизонтальных вкладок
function initAdminTabs() {
    const tabs = document.querySelectorAll('.tab-btn');
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.admin-tab-content').forEach(c => c.classList.remove('active-content'));
            
            tab.classList.add('active');
            const targetId = tab.getAttribute('data-tab');
            const targetContent = document.getElementById(targetId);
            if (targetContent) {
                targetContent.classList.add('active-content');
            }
        });
    });
}

// Вспомогательный POST-клиент для администратора
async function sendAdminPostRequest(url, bodyData, successMessage) {
    const token = localStorage.getItem('accessToken');
    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(bodyData)
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(JSON.stringify(err));
        }

        alert(successMessage);
        return true;
    } catch (e) {
        alert(`Ошибка при сохранении: ${e.message}`);
        return false;
    }
}

// Селекторный хелпер заполнения опций
function fillSelectOptions(elementId, dataset, placeholder = "Выберите...") {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.innerHTML = `<option value="">${placeholder}</option>`;
    dataset.forEach(item => {
        const opt = document.createElement('option');
        opt.value = item.id;
        opt.textContent = item.name || item.username || item.title || item.fio || `ID: ${item.id}`;
        el.appendChild(opt);
    });
}

// ==========================================================================
/* СБОР ДАННЫХ И ИСПРАВЛЕНИЕ ОШИБКИ {"members": ["This field is required."]} */
// ==========================================================================

// Получение списка всех системных аккаунтов (Users)
async function loadSystemUsers() {
    const token = localStorage.getItem('accessToken');
    if (!token) return;
    try {
        const response = await fetch('http://127.0.0.1:8000/api/v1/users/', {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!response.ok) return;
        const users = await response.json();
        
        const container = document.getElementById('group-members-checkboxes');
        if (container) {
            container.innerHTML = '';
            if(users.length === 0) {
                container.innerHTML = '<span style="font-size:12px; color:gray;">Пользователи не найдены</span>';
                return;
            }
            users.forEach(u => {
                const label = document.createElement('label');
                label.className = 'checkbox-label';
                label.innerHTML = `<input type="checkbox" name="group-member" value="${u.id}"> ${u.username}`;
                container.appendChild(label);
            });
        }
    } catch(e) { console.error('Ошибка чтения списка аккаунтов:', e); }
}

// 1. Вкладка: Доступ -> Создание торговой точки (Решение ошибки members)
async function createWorkGroup() {
    const name = document.getElementById('new-group-name').value;
    if (!name) return alert('Введите наименование точки!');

    // Извлекаем ID всех отмеченных чекбоксов пользователей
    const checkedBoxes = document.querySelectorAll('input[name="group-member"]:checked');
    const membersArray = Array.from(checkedBoxes).map(cb => parseInt(cb.value));

    // Важно: Отправляем массив members (даже если он пустой []), чтобы бэкенд не вернул Validation Error
    const payload = {
        name: name,
        members: membersArray 
    };

    const ok = await sendAdminPostRequest('http://127.0.0.1:8000/api/v1/groups/', payload, 'Торговая точка успешно добавлена!');
    if (ok) {
        document.getElementById('new-group-name').value = '';
        document.querySelectorAll('input[name="group-member"]').forEach(cb => cb.checked = false);
        await loadWorkGroups();
    }
}

// 2. Вкладка: Доступ -> Регистрация пользователей
async function registerNewUser() {
    const usernameInput = document.getElementById('reg-username').value;
    const passwordInput = document.getElementById('reg-password').value;
    const isSuper = document.getElementById('reg-superuser').checked;

    if(!usernameInput || !passwordInput) return alert('Заполните логин и пароль!');

    const payload = { username: usernameInput, password: passwordInput, is_superuser: isSuper };
    const ok = await sendAdminPostRequest('http://127.0.0.1:8000/api/v1/users/', payload, 'Пользователь успешно зарегистрирован!');
    if (ok) {
        document.getElementById('reg-username').value = '';
        document.getElementById('reg-password').value = '';
        document.getElementById('reg-superuser').checked = false;
        await loadSystemUsers();
    }
}

// 3. Вкладка: Персонал -> Наем сотрудника
async function createEmployee() {
    const group = document.getElementById('emp-group-id').value;
    const name = document.getElementById('emp-name').value;
    const position = document.getElementById('emp-pos').value;
    const rate = document.getElementById('emp-rate').value;

    if (!group || !name || !position || !rate) return alert('Заполните все поля анкеты!');

    const ok = await sendAdminPostRequest('http://127.0.0.1:8000/api/v1/employees/', { group, name, position, default_daily_rate: rate }, 'Сотрудник принят в штат компании!');
    if (ok) {
        document.getElementById('emp-name').value = '';
        document.getElementById('emp-pos').value = '';
        document.getElementById('emp-rate').value = '';
        loadAllAdminSelectors();
    }
}

// 4. Вкладка: Персонал -> Фиксация смены
async function createWorkShift() {
    const employee = document.getElementById('shift-emp-id').value;
    const date = document.getElementById('shift-date').value;
    const pay = document.getElementById('shift-pay').value;

    if(!employee || !date || !pay) return alert('Заполните параметры смены!');
    await sendAdminPostRequest('http://127.0.0.1:8000/api/v1/shifts/', { employee, date, actual_payout: pay }, 'Рабочая смена проведена!');
}

// 5. Вкладка: Склад -> Создание продукта
async function createProduct() {
    const group = document.getElementById('prod-group-id').value;
    const name = document.getElementById('prod-name').value;
    const waste = document.getElementById('prod-waste').value || 0;

    if (!group || !name) return alert('Заполните параметры номенклатурной карточки!');

    const ok = await sendAdminPostRequest('http://127.0.0.1:8000/api/v1/products/', { group, name, default_waste_percent: waste }, 'Сырье добавлено в справочник!');
    if (ok) {
        document.getElementById('prod-name').value = '';
        document.getElementById('prod-waste').value = '';
        loadAllAdminSelectors();
    }
}

// 6. Вкладка: Склад -> Поставка товара
async function createProductEntry() {
    const product = document.getElementById('entry-prod-id').value;
    const quantity = document.getElementById('entry-qty').value;
    const price = document.getElementById('entry-price').value;

    if(!product || !quantity || !price) return alert('Укажите параметры поставки!');
    await sendAdminPostRequest('http://127.0.0.1:8000/api/v1/product-entries/', { product, quantity, price_per_unit: price }, 'Поставка успешно оприходована!');
}

// 7. Вкладка: Меню -> Создание Блюда
async function createDish() {
    const group = document.getElementById('dish-group-id').value;
    const name = document.getElementById('dish-name').value;
    const price = document.getElementById('dish-price').value;

    if (!group || !name || !price) return alert('Укажите параметры карточки блюда!');

    const ok = await sendAdminPostRequest('http://127.0.0.1:8000/api/v1/dishes/', { group, name, price }, 'Позиция добавлена в продажное меню!');
    if (ok) {
        document.getElementById('dish-name').value = '';
        document.getElementById('dish-price').value = '';
        loadAllAdminSelectors();
    }
}

// 8. Вкладка: Операции -> Ручная продажа
async function createManualSale() {
    const dish = document.getElementById('sale-dish-id').value;
    const qty = document.getElementById('sale-qty').value;
    const date = document.getElementById('sale-date').value;

    if(!dish || !qty || !date) return alert('Заполните спецификацию чека!');
    await sendAdminPostRequest('http://127.0.0.1:8000/api/v1/sales/', { dish, quantity: qty, date }, 'Продажа успешно записана!');
}

// 9. Вкладка: Операции -> Расход
async function createOperatingExpense() {
    const group = document.getElementById('exp-group-id').value;
    const title = document.getElementById('exp-title').value;
    const amount = document.getElementById('exp-amount').value;
    const date = document.getElementById('exp-date').value;

    if(!group || !title || !amount || !date) return alert('Введите параметры затрат!');
    await sendAdminPostRequest('http://127.0.0.1:8000/api/v1/expenses/', { group, title, amount, date }, 'Операционный расход проведен!');
}

// 10. Вкладка: Операции -> Брак
async function createSpoilage() {
    const product = document.getElementById('spoil-prod-id').value;
    const qty = document.getElementById('spoil-qty').value;
    const reason = document.getElementById('spoil-reason').value;
    const date = document.getElementById('spoil-date').value;

    if(!product || !qty || !date) return alert('Укажите параметры акта списания брака!');
    await sendAdminPostRequest('http://127.0.0.1:8000/api/v1/spoilages/', { product, quantity: qty, comment: reason, date }, 'Акт списания брака проведен!');
}

// ==========================================================================
/* СИНХРОНИЗАЦИЯ И ДИНАМИЧЕСКАЯ НАПОЛНЯЕМОСТЬ СЕЛЕКТОРОВ ИЗ API */
// ==========================================================================

async function loadWorkGroups() {
    const token = localStorage.getItem('accessToken');
    if (!token) return;
    try {
        const response = await fetch('http://127.0.0.1:8000/api/v1/groups/', {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!response.ok) return;
        const groups = await response.json();

        // Заполнение всех селекторов торговых точек
        const selectIds = ['group-id', 'prod-group-id', 'dish-group-id', 'emp-group-id', 'exp-group-id'];
        selectIds.forEach(id => {
            const el = document.getElementById(id);
            if (!el) return;
            el.innerHTML = '';
            if (groups.length === 0) {
                el.innerHTML = '<option value="">Нет доступных точек</option>';
                return;
            }
            groups.forEach(g => {
                const opt = document.createElement('option');
                opt.value = g.id;
                opt.textContent = g.name;
                el.appendChild(opt);
            });
        });
    } catch (e) { console.error('Ошибка получения списка точек:', e); }
}

// Динамическая подгрузка справочников для связанных полей форм
async function loadAllAdminSelectors() {
    const token = localStorage.getItem('accessToken');
    if (!token) return;
    try {
        // Подгрузка сотрудников
        const rEmp = await fetch('http://127.0.0.1:8000/api/v1/employees/', { headers: { 'Authorization': `Bearer ${token}` } });
        if(rEmp.ok) fillSelectOptions('shift-emp-id', await rEmp.json(), "Выберите сотрудника...");

        // Подгрузка продуктов справочника
        const rProd = await fetch('http://127.0.0.1:8000/api/v1/products/', { headers: { 'Authorization': `Bearer ${token}` } });
        if(rProd.ok) {
            const prodData = await rProd.json();
            fillSelectOptions('entry-prod-id', prodData, "Выберите сырье...");
            fillSelectOptions('spoil-prod-id', prodData, "Выберите сырье...");
        }

        // Подгрузка блюд меню
        const rDish = await fetch('http://127.0.0.1:8000/api/v1/dishes/', { headers: { 'Authorization': `Bearer ${token}` } });
        if(rDish.ok) fillSelectOptions('sale-dish-id', await rDish.json(), "Выберите позицию меню...");
    } catch(e) { console.error('Ошибка синхронизации селекторов:', e); }
}

// ==========================================================================
/* СЕССИИ, АВТОРИЗАЦИЯ И ОТЧЕТНОСТЬ */
// ==========================================================================

async function checkAuthSession() {
    const token = localStorage.getItem('accessToken');
    const loginBtn = document.getElementById('btn-login-trigger');
    const logoutBtn = document.getElementById('btn-logout');
    const adminToggleBtn = document.getElementById('btn-admin-toggle');
    const userNameLabel = document.getElementById('user-name');

    if (!token) {
        if (loginBtn) loginBtn.classList.remove('hidden');
        if (logoutBtn) logoutBtn.classList.add('hidden');
        if (adminToggleBtn) adminToggleBtn.classList.add('hidden');
        if (userNameLabel) userNameLabel.classList.add('hidden');
        return;
    }

    try {
        const response = await fetch('http://127.0.0.1:8000/api/v1/me/', {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!response.ok) throw new Error();

        const userData = await response.json();
        
        if (loginBtn) loginBtn.classList.add('hidden');
        if (logoutBtn) logoutBtn.classList.remove('hidden');
        if (userNameLabel) {
            userNameLabel.classList.remove('hidden');
            userNameLabel.innerHTML = `<i class="fa-solid fa-circle-user"></i> ${userData.username}`;
        }

        if (adminToggleBtn) {
            if (userData.is_superuser) {
                adminToggleBtn.classList.remove('hidden');
            } else {
                adminToggleBtn.classList.add('hidden');
            }
        }

        await loadWorkGroups();
    } catch (e) {
        localStorage.removeItem('accessToken');
        if (loginBtn) loginBtn.classList.remove('hidden');
        if (logoutBtn) logoutBtn.classList.add('hidden');
        if (adminToggleBtn) adminToggleBtn.classList.add('hidden');
        if (userNameLabel) userNameLabel.classList.add('hidden');
    }
}

async function handleLogin() {
    const usernameInput = document.getElementById('username').value;
    const passwordInput = document.getElementById('password').value;
    try {
        const response = await fetch('http://127.0.0.1:8000/api/token/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: usernameInput, password: passwordInput })
        });
        if (!response.ok) throw new Error('Неверный логин или пароль!');
        const data = await response.json();
        localStorage.setItem('accessToken', data.access);
        localStorage.setItem('refreshToken', data.refresh);

        toggleModal();
        await checkAuthSession();
    } catch (error) { alert(error.message); }
}

function handleLogout() {
    localStorage.removeItem('accessToken');
    localStorage.removeItem('refreshToken');
    hideAdminPanel();
    checkAuthSession();
    clearDashboardUI();
    const groupSelect = document.getElementById('group-id');
    if (groupSelect) {
        groupSelect.innerHTML = '<option value="">Войдите в систему</option>';
    }
}

// ИСПРАВЛЕННАЯ ФУНКЦИЯ ЗАГРУЗКИ ОТЧЕТА (Безопасная обработка структуры JSON)
async function loadDailyReport() {
    const groupId = document.getElementById('group-id').value;
    const date = document.getElementById('report-date').value;
    const token = localStorage.getItem('accessToken');

    if (!groupId) return alert('Выберите торговую точку!');
    if (!token) { alert('Сначала авторизуйтесь!'); toggleModal(); return; }

    try {
        const response = await fetch(`http://127.0.0.1:8000/api/v1/reports/daily/?group_id=${groupId}&date=${date}`, {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (!response.ok) {
            const errData = await response.json();
            alert(`Ошибка: ${errData.error || response.statusText}`);
            return;
        }
        
        const data = await response.json();
        
        // Автоматически определяем, где лежат метрики: во вложенном объекте или в корне ответа
        const rawMetrics = data.metrics ? data.metrics : data;
        
        // Приведение полей к единому формату с защитой от отсутствующих или альтернативных ключей бэкенда
        const normalizedMetrics = {
            total_revenue: rawMetrics.total_revenue ?? rawMetrics.revenue ?? 0,
            total_food_cost: rawMetrics.total_food_cost ?? rawMetrics.food_cost ?? rawMetrics.foodcost ?? 0,
            total_salary_expense: rawMetrics.total_salary_expense ?? rawMetrics.salary_expense ?? rawMetrics.salary ?? 0,
            operating_expenses: rawMetrics.operating_expenses ?? rawMetrics.expenses ?? 0,
            spoilage_losses: rawMetrics.spoilage_losses ?? rawMetrics.spoilage ?? 0,
            net_profit: rawMetrics.net_profit ?? rawMetrics.profit ?? 0
        };

        updateDashboardUI(normalizedMetrics);
    } catch (error) { 
        console.error("Ошибка при обработке отчета:", error);
        alert('Ошибка обработки данных на фронтенде. Проверьте консоль разработчика (F12).'); 
    }
}

function updateDashboardUI(metrics) {
    if (!metrics) return;
    
    // Безопасное присвоение значений элементам интерфейса
    const elementsMap = {
        'metric-revenue': metrics.total_revenue,
        'metric-foodcost': metrics.total_food_cost,
        'metric-salary': metrics.total_salary_expense,
        'metric-expenses': metrics.operating_expenses,
        'metric-spoilage': metrics.spoilage_losses,
        'metric-profit': metrics.net_profit
    };

    for (const [id, value] of Object.entries(elementsMap)) {
        const el = document.getElementById(id);
        if (el) {
            el.innerText = `${(value || 0).toFixed(2)} ₽`;
        }
    }
    
    const profitCard = document.getElementById('profit-card');
    if (profitCard) {
        if ((metrics.net_profit || 0) >= 0) {
            profitCard.className = 'glass-panel metric-card highlight-profit';
        } else {
            profitCard.className = 'glass-panel metric-card highlight-loss';
        }
    }
}

function clearDashboardUI() {
    updateDashboardUI({ total_revenue: 0, total_food_cost: 0, total_salary_expense: 0, operating_expenses: 0, spoilage_losses: 0, net_profit: 0 });
}