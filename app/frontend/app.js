// constant for API URL
const API_URL = '/api';

// State Management
let currentUser = null;
let currentBusinessId = null;
let authToken = localStorage.getItem('auth_token');

// Chart Instances
let expenseChartInstance = null;
let forecastChartInstance = null;
let dashboardForecastChartInstance = null;

// DOM Elements
const views = {
    auth: document.getElementById('auth-view'),
    dashboard: document.getElementById('dashboard-view')
};

const pages = {
    overview: document.getElementById('page-overview'),
    transactions: document.getElementById('page-transactions'),
    analysis: document.getElementById('page-analysis')
};

// Initialization
document.addEventListener('DOMContentLoaded', () => {
    if (authToken) {
        checkAuth();
    } else {
        showView('auth');
    }

    // Set default date to today
    const today = new Date().toISOString().split('T')[0];
    if (document.getElementById('txn-date')) {
        document.getElementById('txn-date').value = today;
    }

    // Initialize Theme
    initTheme();

    // Event Listeners for Forms
    document.getElementById('login-form').addEventListener('submit', handleLogin);
    document.getElementById('register-form').addEventListener('submit', handleRegister);
    document.getElementById('business-form').addEventListener('submit', handleCreateBusiness);
    document.getElementById('txn-form').addEventListener('submit', handleAddTransaction);
});

// Navigation & View Switching
function showView(viewName) {
    Object.values(views).forEach(el => el.style.display = 'none');
    views[viewName].style.display = 'flex'; // or block based on css
    if (viewName === 'dashboard') {
        const sidebar = document.getElementById('sidebar');
        if (window.innerWidth > 768) sidebar.classList.add('active'); // Show sidebar on desktop by default
    }
}

function navigate(pageName) {
    Object.values(pages).forEach(el => el.style.display = 'none');
    pages[pageName].style.display = 'block';

    // Update Sidebar Active State
    document.querySelectorAll('#sidebar li').forEach(li => li.classList.remove('active'));
    // Find li with onclick that contains the pageName
    const activeLi = Array.from(document.querySelectorAll('#sidebar li')).find(li => li.getAttribute('onclick').includes(pageName));
    if (activeLi) activeLi.classList.add('active');

    if (window.innerWidth <= 768) {
        toggleSidebar(); // Close sidebar on mobile nav
    }

    if (currentBusinessId) {
        if (pageName === 'overview') loadDashboardData();
        if (pageName === 'transactions') loadTransactions();
        if (pageName === 'analysis') loadAnalysis();
    }
}

// Auth Functions
function switchAuthTab(tab) {
    document.querySelectorAll('.auth-tabs button').forEach(btn => btn.classList.remove('active'));
    document.getElementById(`tab-${tab}`).classList.add('active');

    document.getElementById('login-form').style.display = tab === 'login' ? 'block' : 'none';
    document.getElementById('register-form').style.display = tab === 'register' ? 'block' : 'none';
    document.getElementById('auth-msg').textContent = '';
}

async function handleLogin(e) {
    e.preventDefault();
    const username = document.getElementById('login-username').value;
    const password = document.getElementById('login-password').value;

    try {
        const res = await fetch(`${API_URL}/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });

        const data = await res.json();
        if (res.ok) {
            authToken = data.token;
            localStorage.setItem('auth_token', authToken);
            checkAuth();
        } else {
            showError(data.error || 'Login failed');
        }
    } catch (err) {
        showError('Network error');
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const username = document.getElementById('reg-username').value;
    const password = document.getElementById('reg-password').value;

    try {
        const res = await fetch(`${API_URL}/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });

        const data = await res.json();
        if (res.ok) {
            alert('Registration successful! Please login.');
            switchAuthTab('login');
        } else {
            showError(data.error || 'Registration failed');
        }
    } catch (err) {
        showError('Network error');
    }
}

async function checkAuth() {
    try {
        const res = await fetch(`${API_URL}/user`, {
            headers: { 'Authorization': `Bearer ${authToken}` }
        });

        if (res.ok) {
            const user = await res.json();
            currentUser = user;
            document.getElementById('display-username').textContent = user.username;
            showView('dashboard');
            loadBusinesses();
        } else {
            logout();
        }
    } catch (err) {
        logout();
    }
}

function logout() {
    authToken = null;
    currentUser = null;
    currentBusinessId = null;
    localStorage.removeItem('auth_token');
    showView('auth');
}

function showError(msg) {
    const el = document.getElementById('auth-msg');
    el.textContent = msg;
    setTimeout(() => el.textContent = '', 3000);
}

// Business Functions
async function loadBusinesses() {
    const res = await fetch(`${API_URL}/businesses`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
    });
    const businesses = await res.json();

    const select = document.getElementById('business-select');
    select.innerHTML = '';

    if (businesses.length > 0) {
        businesses.forEach(b => {
            const opt = document.createElement('option');
            opt.value = b.id;
            opt.textContent = `${b.name} (${b.currency})`;
            opt.dataset.currency = b.currency;
            select.appendChild(opt);
        });
        currentBusinessId = businesses[0].id; // Default to first
        loadDashboardData();
    } else {
        const opt = document.createElement('option');
        opt.textContent = 'No Business Created';
        select.appendChild(opt);
        showModal('new-business-modal');
    }
}

function loadBusinessData() {
    const select = document.getElementById('business-select');
    currentBusinessId = select.value;
    navigate('overview'); // Refresh current view
}

async function handleCreateBusiness(e) {
    e.preventDefault();
    const name = document.getElementById('bus-name').value;
    const currency = document.getElementById('bus-currency').value;

    const res = await fetch(`${API_URL}/businesses`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${authToken}`
        },
        body: JSON.stringify({ name, currency })
    });

    if (res.ok) {
        closeModal('new-business-modal');
        loadBusinesses();
    } else {
        alert('Failed to create business');
    }
}

// Transaction Functions
async function handleAddTransaction(e) {
    e.preventDefault();
    if (!currentBusinessId) return alert('Select a business first');

    const data = {
        business_id: currentBusinessId,
        type: document.getElementById('txn-type').value,
        amount: parseFloat(document.getElementById('txn-amount').value),
        date: document.getElementById('txn-date').value,
        description: document.getElementById('txn-desc').value,
        category_id: document.getElementById('txn-category').value || null
    };

    const res = await fetch(`${API_URL}/transactions`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${authToken}`
        },
        body: JSON.stringify(data)
    });

    if (res.ok) {
        closeModal('transaction-modal');
        document.getElementById('txn-form').reset();
        document.getElementById('txn-date').value = new Date().toISOString().split('T')[0]; // Reset date

        // Refresh data based on active view
        if (pages.overview.style.display !== 'none') loadDashboardData();
        else if (pages.transactions.style.display !== 'none') loadTransactions();
        else if (pages.analysis.style.display !== 'none') loadAnalysis();
    } else {
        alert('Failed to add transaction');
    }
}

async function loadTransactions() {
    if (!currentBusinessId) return;

    const res = await fetch(`${API_URL}/transactions?business_id=${currentBusinessId}`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
    });
    const txns = await res.json();

    renderTransactionsTable(txns);
    renderTransactionsList(txns);
    updateTransactionStats(txns);
}

function renderTransactionsTable(txns) {
    const tbody = document.getElementById('transactions-body');
    tbody.innerHTML = '';

    txns.forEach(t => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${t.date}</td>
            <td>${t.description}</td>
            <td><span class="badge">${t.category_name || 'Uncategorized'}</span></td>
            <td><span class="badge ${t.type === 'income' ? 'success' : 'danger'}">${t.type}</span></td>
            <td class="${t.type === 'income' ? 'text-success' : 'text-danger'}">
                ${t.type === 'income' ? '+' : '-'}${formatCurrency(t.amount)}
            </td>
        `;
        tbody.appendChild(row);
    });
}

function renderTransactionsList(txns) {
    // For mobile or recent activity
    const list = document.getElementById('transactions-mobile-list');
    list.innerHTML = '';

    txns.forEach(t => {
        const item = document.createElement('div');
        item.className = 'activity-item';
        item.innerHTML = `
            <div class="icon-box ${t.type === 'income' ? 'success' : 'danger'}">
                <i class="fa-solid ${t.type === 'income' ? 'fa-arrow-down' : 'fa-arrow-up'}"></i>
            </div>
            <div class="details">
                <h4>${t.description}</h4>
                <p>${t.date} • ${t.category_name || 'General'}</p>
            </div>
            <div class="amount ${t.type === 'income' ? 'text-success' : 'text-danger'}">
                ${t.type === 'income' ? '+' : '-'}${formatCurrency(t.amount)}
            </div>
        `;
        list.appendChild(item);
    });
}

function updateTransactionStats(txns) {
    let income = 0, expense = 0;
    txns.forEach(t => {
        if (t.type === 'income') income += t.amount;
        else expense += t.amount;
    });
    const balance = income - expense;

    if (document.getElementById('txn-stat-balance'))
        document.getElementById('txn-stat-balance').textContent = formatCurrency(balance);
    if (document.getElementById('txn-stat-income'))
        document.getElementById('txn-stat-income').textContent = formatCurrency(income);
    if (document.getElementById('txn-stat-expense'))
        document.getElementById('txn-stat-expense').textContent = formatCurrency(expense);

    // Update export link
    const exportLink = document.getElementById('export-link');
    if (exportLink) {
        exportLink.href = `${API_URL}/export?business_id=${currentBusinessId}&token=${authToken}`;
    }
}

// Dashboard Functions
async function loadDashboardData() {
    if (!currentBusinessId) return;

    // Summary
    const sumRes = await fetch(`${API_URL}/analysis/summary?business_id=${currentBusinessId}`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
    });
    const summary = await sumRes.json();

    // Update Header Stats
    document.getElementById('hero-total-balance').textContent = formatCurrency(summary.income - summary.expense);
    document.getElementById('stat-income').textContent = formatCurrency(summary.income);
    document.getElementById('stat-expense').textContent = formatCurrency(summary.expense);

    // Savings Rate
    document.getElementById('stat-savings').textContent = `${summary.savings_rate}%`;
    document.getElementById('savings-progress').style.width = `${Math.min(summary.savings_rate, 100)}%`;

    // Top Categories
    const topCatsList = document.getElementById('overview-top-cats');
    topCatsList.innerHTML = '';
    summary.top_categories.forEach(c => {
        const div = document.createElement('div');
        div.className = 'cat-item';
        div.innerHTML = `
            <span>${c.name}</span>
            <span>${formatCurrency(c.total)}</span>
        `;
        topCatsList.appendChild(div);
    });

    // Recent Activity (use the summary data)
    const recentList = document.getElementById('overview-recent-list');
    recentList.innerHTML = '';
    summary.recent_transactions.forEach(t => {
        const item = document.createElement('div');
        item.className = 'activity-item';
        item.innerHTML = `
             <div class="icon-box ${t.type === 'income' ? 'success' : 'danger'}">
                <i class="fa-solid ${t.type === 'income' ? 'fa-arrow-down' : 'fa-arrow-up'}"></i>
            </div>
            <div class="details">
                <h4>${t.description}</h4>
                <p>${t.date}</p>
            </div>
            <div class="amount ${t.type === 'income' ? 'text-success' : 'text-danger'}">
                ${t.type === 'income' ? '+' : '-'}${formatCurrency(t.amount)}
            </div>
        `;
        recentList.appendChild(item);
    });

    // Budget Widget (Mock Logic for now as API doesn't send budget limit)
    const budgetLimit = 5000;
    const usedPercent = Math.min((summary.expense / budgetLimit) * 100, 100);
    document.getElementById('budget-percent').textContent = `${Math.round(usedPercent)}% Used`;
    document.getElementById('budget-progress').style.width = `${usedPercent}%`;

    // Forecast Chart
    loadForecastChart('dashboardForecastChart');
}

// Analysis Functions
async function loadAnalysis() {
    if (!currentBusinessId) return;

    // Breakdown Chart
    const breakRes = await fetch(`${API_URL}/analysis/breakdown?business_id=${currentBusinessId}`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
    });
    const breakdown = await breakRes.json();
    renderExpenseChart(breakdown);

    // Forecast Chart
    loadForecastChart('forecastChart');

    // Anomalies
    const anomRes = await fetch(`${API_URL}/analysis/anomalies?business_id=${currentBusinessId}`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
    });
    const anomalies = await anomRes.json();
    const anomList = document.getElementById('anomaly-list');
    anomList.innerHTML = '';
    if (anomalies.length === 0) {
        anomList.innerHTML = '<li>No anomalies detected.</li>';
    } else {
        anomalies.forEach(t => {
            const li = document.createElement('li');
            li.innerHTML = `
                <strong>${t.date}</strong>: ${t.description} - ${formatCurrency(t.amount)} 
                <span class="badge warning">Z-Score: ${t.z_score}</span>
            `;
            anomList.appendChild(li);
        });
    }
}

// Chart Rendering
async function loadForecastChart(canvasId) {
    const res = await fetch(`${API_URL}/analysis/forecast?business_id=${currentBusinessId}&days=30`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
    });
    const forecast = await res.json();

    const ctx = document.getElementById(canvasId).getContext('2d');
    const labels = forecast.map(f => f.date);
    const data = forecast.map(f => f.predicted_balance);

    if (canvasId === 'dashboardForecastChart') {
        if (dashboardForecastChartInstance) dashboardForecastChartInstance.destroy();
        dashboardForecastChartInstance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Projected Balance',
                    data: data,
                    borderColor: '#4361ee',
                    backgroundColor: 'rgba(67, 97, 238, 0.1)',
                    fill: true,
                    tension: 0.4
                }]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });
    } else {
        if (forecastChartInstance) forecastChartInstance.destroy();
        forecastChartInstance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Projected Balance',
                    data: data,
                    borderColor: '#4cc9f0',
                    fill: false
                }]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });
    }
}

function renderExpenseChart(data) {
    const ctx = document.getElementById('expenseChart').getContext('2d');

    if (expenseChartInstance) expenseChartInstance.destroy();

    expenseChartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: data.map(d => d.name),
            datasets: [{
                data: data.map(d => d.total),
                backgroundColor: [
                    '#4361ee', '#3f37c9', '#480ca8', '#4cc9f0', '#f72585', '#b5179e', '#7209b7'
                ]
            }]
        },
        options: { responsive: true, maintainAspectRatio: false }
    });
}


// UI Utilities
function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    sidebar.classList.toggle('active');
}

// Theme Management
function initTheme() {
    const savedTheme = localStorage.getItem('theme') || 'light';
    document.documentElement.setAttribute('data-theme', savedTheme);
    updateThemeIcon(savedTheme);
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';

    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    updateThemeIcon(newTheme);
}

function updateThemeIcon(theme) {
    const icons = document.querySelectorAll('.theme-toggle i');
    icons.forEach(icon => {
        if (theme === 'dark') {
            icon.classList.remove('fa-moon');
            icon.classList.add('fa-sun');
        } else {
            icon.classList.remove('fa-sun');
            icon.classList.add('fa-moon');
        }
    });
}

function showModal(id) {
    document.getElementById(id).style.display = 'block';
    if (id === 'transaction-modal') updateCategories();
}

function closeModal(id) {
    document.getElementById(id).style.display = 'none';
}

async function updateCategories() {
    // Populate categories in modal
    const res = await fetch(`${API_URL}/categories`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
    });
    const cats = await res.json();
    const select = document.getElementById('txn-category');
    select.innerHTML = '<option value="">Auto-Detect</option>';
    cats.forEach(c => {
        const opt = document.createElement('option');
        opt.value = c.id;
        opt.textContent = c.name;
        select.appendChild(opt);
    });
}

function formatCurrency(amount) {
    // Get currency symbol from selected business logic ideally
    const select = document.getElementById('business-select');
    let currency = 'USD';
    if (select.options.length > 0 && select.selectedIndex >= 0) {
        currency = select.options[select.selectedIndex].dataset.currency || 'USD';
    }

    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: currency
    }).format(amount);
}

// Search and Filter
function filterTransactions() {
    const query = document.getElementById('txn-search').value.toLowerCase();
    const type = document.getElementById('txn-filter-type').value;

    const rows = document.querySelectorAll('#transactions-body tr');
    rows.forEach(row => {
        const text = row.innerText.toLowerCase();
        const rowType = row.querySelector('td:nth-child(4) span').innerText.toLowerCase();

        let match = text.includes(query);
        if (type !== 'all' && rowType !== type) match = false;

        row.style.display = match ? '' : 'none';
    });
}
