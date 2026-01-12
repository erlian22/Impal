// ============================================================================
// TelU Review Dashboard - Main JavaScript
// ============================================================================

const API_BASE = '';

// ============================================================================
// Utility Functions
// ============================================================================

function getToken() {
    return localStorage.getItem('telu_token');
}

function setToken(token) {
    localStorage.setItem('telu_token', token);
}

function getUser() {
    const user = localStorage.getItem('telu_user');
    return user ? JSON.parse(user) : null;
}

function setUser(user) {
    localStorage.setItem('telu_user', JSON.stringify(user));
}

function logout() {
    localStorage.removeItem('telu_token');
    localStorage.removeItem('telu_user');
    window.location.href = '/';
}

function showAlert(message, type = 'success') {
    const alertContainer = document.getElementById('alert-container');
    if (!alertContainer) return;

    const alert = document.createElement('div');
    alert.className = `alert alert-${type} fade-in`;
    alert.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
        <span>${message}</span>
    `;
    alertContainer.appendChild(alert);

    setTimeout(() => {
        alert.remove();
    }, 5000);
}

function showLoading(container) {
    container.innerHTML = `
        <div class="loading">
            <div class="spinner"></div>
        </div>
    `;
}

async function apiRequest(endpoint, options = {}) {
    const token = getToken();
    const headers = {
        ...options.headers,
    };

    if (token && !(options.body instanceof FormData)) {
        headers['Authorization'] = `Bearer ${token}`;
    }

    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            ...options,
            headers,
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Terjadi kesalahan');
        }

        return data;
    } catch (error) {
        throw error;
    }
}

// ============================================================================
// Navbar Scroll Effect
// ============================================================================

function initNavbarScroll() {
    const navbar = document.querySelector('.navbar');
    if (!navbar) return;

    window.addEventListener('scroll', () => {
        if (window.scrollY > 50) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
    });
}

// ============================================================================
// Authentication
// ============================================================================

async function handleLogin(event) {
    event.preventDefault();
    const form = event.target;
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;

    try {
        submitBtn.innerHTML = '<div class="spinner" style="width: 20px; height: 20px;"></div>';
        submitBtn.disabled = true;

        const formData = new FormData(form);
        const response = await apiRequest('/api/login', {
            method: 'POST',
            body: formData,
        });

        setToken(response.token);
        setUser(response.user);

        if (response.user.is_admin) {
            window.location.href = '/admin';
        } else {
            window.location.href = '/review';
        }
    } catch (error) {
        showAlert(error.message, 'error');
    } finally {
        submitBtn.innerHTML = originalText;
        submitBtn.disabled = false;
    }
}

async function handleRegister(event) {
    event.preventDefault();
    const form = event.target;
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;

    // Validate password match
    const password = form.querySelector('[name="password"]').value;
    const confirmPassword = form.querySelector('[name="confirm_password"]').value;

    if (password !== confirmPassword) {
        showAlert('Password tidak cocok', 'error');
        return;
    }

    try {
        submitBtn.innerHTML = '<div class="spinner" style="width: 20px; height: 20px;"></div>';
        submitBtn.disabled = true;

        const formData = new FormData(form);
        formData.delete('confirm_password');

        const response = await apiRequest('/api/register', {
            method: 'POST',
            body: formData,
        });

        setToken(response.token);
        setUser(response.user);
        window.location.href = '/review';
    } catch (error) {
        showAlert(error.message, 'error');
    } finally {
        submitBtn.innerHTML = originalText;
        submitBtn.disabled = false;
    }
}

// ============================================================================
// Review Form
// ============================================================================

async function loadCategories() {
    const container = document.getElementById('category-container');
    if (!container) return;

    try {
        const categories = await apiRequest('/api/categories');
        container.innerHTML = categories.map(cat => `
            <div class="category-item">
                <input type="radio" name="category_id" id="cat-${cat.id}" value="${cat.id}" required>
                <label for="cat-${cat.id}">
                    <i class="fas fa-${cat.icon}"></i>
                    <span>${cat.name}</span>
                </label>
            </div>
        `).join('');
    } catch (error) {
        container.innerHTML = '<p class="text-muted">Gagal memuat kategori</p>';
    }
}

async function handleReviewSubmit(event) {
    event.preventDefault();
    const form = event.target;
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;

    try {
        submitBtn.innerHTML = '<div class="spinner" style="width: 20px; height: 20px;"></div> Menganalisis...';
        submitBtn.disabled = true;

        const formData = new FormData(form);

        // Add token if logged in
        const token = getToken();
        if (token) {
            formData.append('token', token);
        }

        // Handle anonymous checkbox
        const isAnonymous = form.querySelector('[name="is_anonymous"]')?.checked || false;
        formData.set('is_anonymous', isAnonymous);

        const response = await apiRequest('/api/reviews', {
            method: 'POST',
            body: formData,
        });

        // Show success with AI analysis
        showReviewSuccess(response);
        form.reset();

    } catch (error) {
        showAlert(error.message, 'error');
    } finally {
        submitBtn.innerHTML = originalText;
        submitBtn.disabled = false;
    }
}

function showReviewSuccess(response) {
    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    modal.innerHTML = `
        <div class="modal-content fade-in" style="background: white; border-radius: 12px; padding: 2rem; max-width: 500px; margin: 2rem; text-align: center;">
            <div style="width: 80px; height: 80px; background: linear-gradient(135deg, #28a745, #34ce57); border-radius: 50%; display: flex; align-items: center; justify-content: center; margin: 0 auto 1.5rem;">
                <i class="fas fa-check" style="font-size: 2rem; color: white;"></i>
            </div>
            <h2 style="margin-bottom: 0.5rem; color: #212529;">Review Terkirim!</h2>
            <p style="color: #6c757d; margin-bottom: 1.5rem;">Terima kasih atas feedback Anda</p>

            <div style="background: #f8f9fa; border-radius: 8px; padding: 1rem; text-align: left; margin-bottom: 1.5rem;">
                <h4 style="margin-bottom: 0.75rem; font-size: 0.875rem; color: #6c757d;">Hasil Analisis AI:</h4>
                <div style="display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.5rem;">
                    <span class="badge badge-${response.ai_analysis.sentiment}">${response.ai_analysis.sentiment}</span>
                    <span class="badge badge-category">Score: ${(response.ai_analysis.sentiment_score * 100).toFixed(0)}%</span>
                </div>
                <p style="font-size: 0.875rem; color: #495057; margin: 0;">${response.ai_analysis.summary}</p>
            </div>

            <button onclick="this.closest('.modal-overlay').remove()" class="btn btn-primary" style="background: #E31937; color: white;">
                Tutup
            </button>
        </div>
    `;
    modal.style.cssText = 'position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.5); display: flex; align-items: center; justify-content: center; z-index: 9999;';
    document.body.appendChild(modal);
}

function handleFileUpload(input) {
    const preview = document.getElementById('image-preview');
    const label = input.closest('.file-upload');

    if (input.files && input.files[0]) {
        const file = input.files[0];

        if (!file.type.startsWith('image/')) {
            showAlert('File harus berupa gambar', 'error');
            input.value = '';
            return;
        }

        if (file.size > 5 * 1024 * 1024) {
            showAlert('Ukuran file maksimal 5MB', 'error');
            input.value = '';
            return;
        }

        const reader = new FileReader();
        reader.onload = (e) => {
            if (preview) {
                preview.innerHTML = `<img src="${e.target.result}" style="max-width: 200px; max-height: 150px; border-radius: 8px;">`;
            }
            label.querySelector('p').textContent = file.name;
        };
        reader.readAsDataURL(file);
    }
}

// ============================================================================
// Admin Dashboard
// ============================================================================

let statsChart, categoryChart, ratingChart;

async function loadAdminStats() {
    try {
        const stats = await apiRequest('/api/admin/stats');
        renderAdminStats(stats);
    } catch (error) {
        showAlert('Gagal memuat statistik', 'error');
    }
}

function renderAdminStats(stats) {
    // Update stat cards
    document.getElementById('total-reviews').textContent = stats.total_reviews;
    document.getElementById('avg-rating').textContent = stats.avg_rating.toFixed(1);
    document.getElementById('positive-count').textContent = stats.sentiment_distribution.positive || 0;
    document.getElementById('negative-count').textContent = stats.sentiment_distribution.negative || 0;

    // Render sentiment chart
    renderSentimentChart(stats.sentiment_distribution);

    // Render category chart
    renderCategoryChart(stats.category_distribution);

    // Render rating chart
    renderRatingChart(stats.rating_distribution);

    // Render recent reviews
    renderRecentReviews(stats.recent_reviews);

    // Render negative reviews (priority)
    renderNegativeReviews(stats.negative_reviews);
}

function renderSentimentChart(data) {
    const ctx = document.getElementById('sentiment-chart');
    if (!ctx) return;

    if (statsChart) statsChart.destroy();

    statsChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Positif', 'Negatif', 'Netral'],
            datasets: [{
                data: [data.positive || 0, data.negative || 0, data.neutral || 0],
                backgroundColor: ['#28a745', '#dc3545', '#ffc107'],
                borderWidth: 0,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                }
            }
        }
    });
}

function renderCategoryChart(data) {
    const ctx = document.getElementById('category-chart');
    if (!ctx) return;

    if (categoryChart) categoryChart.destroy();

    const labels = Object.keys(data);
    const values = Object.values(data);

    categoryChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Jumlah Review',
                data: values,
                backgroundColor: '#E31937',
                borderRadius: 4,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false,
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    }
                }
            }
        }
    });
}

function renderRatingChart(data) {
    const ctx = document.getElementById('rating-chart');
    if (!ctx) return;

    if (ratingChart) ratingChart.destroy();

    const labels = ['1 Star', '2 Stars', '3 Stars', '4 Stars', '5 Stars'];
    const values = [data[1] || 0, data[2] || 0, data[3] || 0, data[4] || 0, data[5] || 0];

    ratingChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Jumlah',
                data: values,
                backgroundColor: ['#dc3545', '#fd7e14', '#ffc107', '#20c997', '#28a745'],
                borderRadius: 4,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: 'y',
            plugins: {
                legend: {
                    display: false,
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    }
                }
            }
        }
    });
}

function renderRecentReviews(reviews) {
    const container = document.getElementById('recent-reviews');
    if (!container) return;

    if (reviews.length === 0) {
        container.innerHTML = '<p class="text-muted text-center">Belum ada review</p>';
        return;
    }

    container.innerHTML = reviews.map(review => `
        <div class="review-item ${review.sentiment || 'neutral'}">
            <div class="review-header">
                <span class="review-author">${review.nama}</span>
                <div class="review-meta">
                    <span class="review-rating">${'★'.repeat(review.rating)}${'☆'.repeat(5 - review.rating)}</span>
                    <span>${new Date(review.created_at).toLocaleDateString('id-ID')}</span>
                </div>
            </div>
            <div class="review-body">${review.kritik}</div>
            <div class="review-footer">
                <span class="badge badge-category">${review.category || 'Umum'}</span>
                ${review.sentiment ? `<span class="badge badge-${review.sentiment}">${review.sentiment}</span>` : ''}
            </div>
        </div>
    `).join('');
}

function renderNegativeReviews(reviews) {
    const container = document.getElementById('negative-reviews');
    if (!container) return;

    if (reviews.length === 0) {
        container.innerHTML = '<p class="text-muted text-center">Tidak ada review negatif</p>';
        return;
    }

    container.innerHTML = reviews.map(review => `
        <div class="review-item negative">
            <div class="review-header">
                <span class="review-author">${review.nama}</span>
                <div class="review-meta">
                    <span class="review-rating">${'★'.repeat(review.rating)}${'☆'.repeat(5 - review.rating)}</span>
                    <span>${new Date(review.created_at).toLocaleDateString('id-ID')}</span>
                </div>
            </div>
            <div class="review-body">${review.kritik}</div>
            ${review.saran ? `<div class="review-body"><strong>Saran:</strong> ${review.saran}</div>` : ''}
            ${review.ai_summary ? `<div class="review-body text-muted"><em>AI: ${review.ai_summary}</em></div>` : ''}
            <div class="review-footer">
                <span class="badge badge-category">${review.category || 'Umum'}</span>
            </div>
        </div>
    `).join('');
}

async function exportReviews() {
    try {
        const reviews = await apiRequest('/api/admin/export');
        const csv = convertToCSV(reviews);
        downloadCSV(csv, 'telu_reviews_export.csv');
        showAlert('Export berhasil!', 'success');
    } catch (error) {
        showAlert('Gagal export data', 'error');
    }
}

function convertToCSV(data) {
    if (data.length === 0) return '';

    const headers = Object.keys(data[0]);
    const rows = data.map(row =>
        headers.map(header => {
            let value = row[header];
            if (typeof value === 'string') {
                value = value.replace(/"/g, '""');
                if (value.includes(',') || value.includes('\n')) {
                    value = `"${value}"`;
                }
            }
            return value;
        }).join(',')
    );

    return [headers.join(','), ...rows].join('\n');
}

function downloadCSV(csv, filename) {
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    link.click();
}

// ============================================================================
// Initialize
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    initNavbarScroll();

    // Check auth state and update UI
    const user = getUser();
    const authButtons = document.getElementById('auth-buttons');
    const userMenu = document.getElementById('user-menu');

    if (user && authButtons && userMenu) {
        authButtons.classList.add('hidden');
        userMenu.classList.remove('hidden');
        userMenu.querySelector('.user-name').textContent = user.nama;
    }

    // Initialize forms
    const loginForm = document.getElementById('login-form');
    if (loginForm) {
        loginForm.addEventListener('submit', handleLogin);
    }

    const registerForm = document.getElementById('register-form');
    if (registerForm) {
        registerForm.addEventListener('submit', handleRegister);
    }

    const reviewForm = document.getElementById('review-form');
    if (reviewForm) {
        loadCategories();
        reviewForm.addEventListener('submit', handleReviewSubmit);

        // Populate name from user if logged in
        if (user) {
            const nameInput = reviewForm.querySelector('[name="nama"]');
            if (nameInput) {
                nameInput.value = user.nama;
            }
        }
    }

    // Initialize admin dashboard
    if (document.getElementById('admin-dashboard')) {
        loadAdminStats();

        // Refresh stats every 30 seconds
        setInterval(loadAdminStats, 30000);
    }

    // File upload handler
    const fileInput = document.getElementById('image-upload');
    if (fileInput) {
        fileInput.addEventListener('change', () => handleFileUpload(fileInput));
    }
});
