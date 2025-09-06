// SSB Coach 1A - Frontend JavaScript
// Client-side functionality and interactivity

(function() {
    'use strict';

    // Application namespace
    window.SSBCoach = {
        config: {
            apiBaseUrl: window.location.origin,
            version: '1.0.0'
        },
        utils: {},
        components: {},
        analytics: {}
    };

    // ===========================================
    // UTILITY FUNCTIONS
    // ===========================================

    SSBCoach.utils = {
        // Show loading spinner
        showLoading: function(element) {
            if (element) {
                element.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Loading...';
                element.disabled = true;
            }
        },

        // Hide loading spinner
        hideLoading: function(element, originalText) {
            if (element) {
                element.innerHTML = originalText || element.dataset.originalText || 'Submit';
                element.disabled = false;
            }
        },

        // Show toast notification
        showToast: function(message, type = 'info') {
            const toastHtml = `
                <div class="toast align-items-center text-white bg-${type} border-0" role="alert" aria-live="assertive" aria-atomic="true">
                    <div class="d-flex">
                        <div class="toast-body">
                            <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-triangle' : 'info-circle'} me-2"></i>
                            ${message}
                        </div>
                        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
                    </div>
                </div>
            `;

            // Create toast container if it doesn't exist
            let toastContainer = document.getElementById('toast-container');
            if (!toastContainer) {
                toastContainer = document.createElement('div');
                toastContainer.id = 'toast-container';
                toastContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
                toastContainer.style.zIndex = '9999';
                document.body.appendChild(toastContainer);
            }

            // Add toast to container
            const toastElement = document.createElement('div');
            toastElement.innerHTML = toastHtml;
            toastContainer.appendChild(toastElement.firstElementChild);

            // Initialize and show toast
            const toast = new bootstrap.Toast(toastElement.firstElementChild);
            toast.show();

            // Remove toast element after it's hidden
            toastElement.firstElementChild.addEventListener('hidden.bs.toast', function() {
                this.remove();
            });
        },

        // Format date
        formatDate: function(dateString) {
            const date = new Date(dateString);
            return date.toLocaleDateString('en-IN', {
                year: 'numeric',
                month: 'long',
                day: 'numeric'
            });
        },

        // Format time
        formatTime: function(minutes) {
            const hours = Math.floor(minutes / 60);
            const mins = minutes % 60;
            return hours > 0 ? `${hours}h ${mins}m` : `${mins}m`;
        },

        // Validate email
        isValidEmail: function(email) {
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            return emailRegex.test(email);
        },

        // Copy to clipboard
        copyToClipboard: function(text) {
            navigator.clipboard.writeText(text).then(function() {
                SSBCoach.utils.showToast('Copied to clipboard!', 'success');
            }).catch(function() {
                SSBCoach.utils.showToast('Failed to copy to clipboard', 'error');
            });
        }
    };

    // ===========================================
    // ANALYTICS TRACKING
    // ===========================================

    SSBCoach.analytics = {
        // Track page view
        trackPageView: function(page) {
            if (typeof gtag === 'function') {
                gtag('config', 'GA_MEASUREMENT_ID', {
                    page_title: document.title,
                    page_location: window.location.href
                });
            }

            // Send to backend analytics
            this.sendEvent('page_view', {
                page: page || window.location.pathname,
                referrer: document.referrer,
                user_agent: navigator.userAgent
            });
        },

        // Track user action
        trackAction: function(action, target, value) {
            this.sendEvent('user_action', {
                action: action,
                target: target,
                value: value
            });
        },

        // Send event to backend
        sendEvent: function(eventType, eventData) {
            fetch('/api/analytics/event', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    event_type: eventType,
                    event_data: eventData
                })
            }).catch(function(error) {
                console.warn('Analytics tracking failed:', error);
            });
        }
    };

    // ===========================================
    // FORM HANDLING
    // ===========================================

    SSBCoach.components.forms = {
        // Initialize all forms
        init: function() {
            // Handle all form submissions with loading states
            document.querySelectorAll('form[data-async]').forEach(function(form) {
                form.addEventListener('submit', function(e) {
                    const submitButton = form.querySelector('button[type="submit"]');
                    if (submitButton) {
                        submitButton.dataset.originalText = submitButton.innerHTML;
                        SSBCoach.utils.showLoading(submitButton);
                    }
                });
            });

            // Real-time form validation
            document.querySelectorAll('input[required], textarea[required]').forEach(function(field) {
                field.addEventListener('blur', function() {
                    this.classList.toggle('is-invalid', !this.validity.valid);
                    this.classList.toggle('is-valid', this.validity.valid);
                });
            });

            // Password confirmation validation
            const confirmPasswordField = document.getElementById('confirm_password');
            if (confirmPasswordField) {
                confirmPasswordField.addEventListener('input', function() {
                    const password = document.getElementById('password');
                    if (password && this.value) {
                        const isValid = password.value === this.value;
                        this.classList.toggle('is-invalid', !isValid);
                        this.classList.toggle('is-valid', isValid);
                    }
                });
            }
        }
    };

    // ===========================================
    // TEST FUNCTIONALITY
    // ===========================================

    SSBCoach.components.tests = {
        timer: null,
        timeRemaining: 0,

        // Start test timer
        startTimer: function(duration) {
            this.timeRemaining = duration * 60; // Convert minutes to seconds
            const timerElement = document.getElementById('test-timer');
            
            if (!timerElement) return;

            this.timer = setInterval(function() {
                const minutes = Math.floor(SSBCoach.components.tests.timeRemaining / 60);
                const seconds = SSBCoach.components.tests.timeRemaining % 60;
                
                timerElement.textContent = `${minutes}:${seconds.toString().padStart(2, '0')}`;
                
                // Warning when 5 minutes left
                if (SSBCoach.components.tests.timeRemaining === 300) {
                    timerElement.className = 'text-warning fw-bold';
                    SSBCoach.utils.showToast('⏰ Only 5 minutes remaining!', 'warning');
                }
                
                // Critical warning when 1 minute left
                if (SSBCoach.components.tests.timeRemaining === 60) {
                    timerElement.className = 'text-danger fw-bold';
                    SSBCoach.utils.showToast('⚠️ Only 1 minute remaining!', 'error');
                }
                
                // Auto-submit when time is up
                if (SSBCoach.components.tests.timeRemaining <= 0) {
                    clearInterval(SSBCoach.components.tests.timer);
                    SSBCoach.components.tests.autoSubmitTest();
                }
                
                SSBCoach.components.tests.timeRemaining--;
            }, 1000);
        },

        // Auto-submit test when time is up
        autoSubmitTest: function() {
            const testForm = document.getElementById('test-form');
            if (testForm) {
                SSBCoach.utils.showToast('⏰ Time\'s up! Submitting your test...', 'info');
                testForm.submit();
            }
        },

        // Save test progress
        saveProgress: function() {
            const testForm = document.getElementById('test-form');
            if (!testForm) return;

            const formData = new FormData(testForm);
            const answers = {};
            
            for (let [key, value] of formData.entries()) {
                if (key.startsWith('question_')) {
                    answers[key] = value;
                }
            }

            localStorage.setItem('test_progress', JSON.stringify({
                testId: testForm.dataset.testId,
                answers: answers,
                timestamp: Date.now()
            }));
        },

        // Load saved test progress
        loadProgress: function() {
            const savedProgress = localStorage.getItem('test_progress');
            if (!savedProgress) return;

            const progress = JSON.parse(savedProgress);
            const currentTestId = document.getElementById('test-form')?.dataset.testId;
            
            if (progress.testId !== currentTestId) return;

            // Restore answers
            Object.keys(progress.answers).forEach(function(questionKey) {
                const input = document.querySelector(`[name="${questionKey}"][value="${progress.answers[questionKey]}"]`);
                if (input) {
                    input.checked = true;
                }
            });

            SSBCoach.utils.showToast('Previous progress restored', 'success');
        }
    };

    // ===========================================
    // SEARCH FUNCTIONALITY
    // ===========================================

    SSBCoach.components.search = {
        init: function() {
            const searchInputs = document.querySelectorAll('input[data-search]');
            
            searchInputs.forEach(function(input) {
                let searchTimeout;
                
                input.addEventListener('input', function() {
                    clearTimeout(searchTimeout);
                    searchTimeout = setTimeout(function() {
                        SSBCoach.components.search.performSearch(input);
                    }, 300);
                });
            });
        },

        performSearch: function(input) {
            const query = input.value.trim();
            const searchType = input.dataset.search;
            
            if (query.length < 2) return;

            // Show loading
            const resultsContainer = document.getElementById(input.dataset.results);
            if (resultsContainer) {
                resultsContainer.innerHTML = '<div class="text-center py-3"><i class="fas fa-spinner fa-spin"></i> Searching...</div>';
            }

            // Perform search
            fetch(`/api/${searchType}/search?q=${encodeURIComponent(query)}`)
                .then(response => response.json())
                .then(data => {
                    if (data.success && resultsContainer) {
                        SSBCoach.components.search.displayResults(resultsContainer, data.data, searchType);
                    }
                })
                .catch(error => {
                    console.error('Search failed:', error);
                    if (resultsContainer) {
                        resultsContainer.innerHTML = '<div class="text-center py-3 text-muted">Search failed. Please try again.</div>';
                    }
                });
        },

        displayResults: function(container, results, type) {
            if (!results || results.length === 0) {
                container.innerHTML = '<div class="text-center py-3 text-muted">No results found</div>';
                return;
            }

            let html = '<div class="list-group">';
            
            results.forEach(function(item) {
                if (type === 'tests') {
                    html += `
                        <a href="/tests/${item.id}" class="list-group-item list-group-item-action">
                            <div class="d-flex w-100 justify-content-between">
                                <h6 class="mb-1">${item.title}</h6>
                                <small class="text-muted">${item.difficulty}</small>
                            </div>
                            <p class="mb-1">${item.description}</p>
                            <small class="text-muted">
                                <i class="fas fa-clock me-1"></i>${item.time_limit} mins
                                ${item.is_premium ? '<span class="badge bg-warning ms-2">Premium</span>' : ''}
                            </small>
                        </a>
                    `;
                } else if (type === 'blog') {
                    html += `
                        <a href="/blog/${item.slug}" class="list-group-item list-group-item-action">
                            <div class="d-flex w-100 justify-content-between">
                                <h6 class="mb-1">${item.title}</h6>
                                <small class="text-muted">${SSBCoach.utils.formatDate(item.created_at)}</small>
                            </div>
                            <p class="mb-1">${item.excerpt}</p>
                            <small class="text-muted">
                                <i class="fas fa-eye me-1"></i>${item.views} views
                                <span class="badge bg-secondary ms-2">${item.category}</span>
                            </small>
                        </a>
                    `;
                }
            });
            
            html += '</div>';
            container.innerHTML = html;
        }
    };

    // ===========================================
    // THEME MANAGEMENT
    // ===========================================

    SSBCoach.components.theme = {
        init: function() {
            const themeToggle = document.getElementById('theme-toggle');
            const savedTheme = localStorage.getItem('theme') || 'light';
            
            this.setTheme(savedTheme);
            
            if (themeToggle) {
                themeToggle.addEventListener('click', function() {
                    const currentTheme = document.body.getAttribute('data-theme');
                    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
                    SSBCoach.components.theme.setTheme(newTheme);
                });
            }
        },

        setTheme: function(theme) {
            document.body.setAttribute('data-theme', theme);
            localStorage.setItem('theme', theme);
            
            const themeToggle = document.getElementById('theme-toggle');
            if (themeToggle) {
                const icon = themeToggle.querySelector('i');
                if (icon) {
                    icon.className = theme === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
                }
            }
        }
    };

    // ===========================================
    // NAVIGATION ENHANCEMENTS
    // ===========================================

    SSBCoach.components.navigation = {
        init: function() {
            // Highlight active navigation items
            const currentPath = window.location.pathname;
            const navLinks = document.querySelectorAll('.navbar-nav .nav-link');
            
            navLinks.forEach(function(link) {
                const href = link.getAttribute('href');
                if (href && currentPath.startsWith(href) && href !== '/') {
                    link.classList.add('active');
                } else if (href === '/' && currentPath === '/') {
                    link.classList.add('active');
                }
            });

            // Mobile menu auto-close on item click
            const mobileNavLinks = document.querySelectorAll('.navbar-nav .nav-link');
            const navbarCollapse = document.querySelector('.navbar-collapse');
            
            mobileNavLinks.forEach(function(link) {
                link.addEventListener('click', function() {
                    if (navbarCollapse && navbarCollapse.classList.contains('show')) {
                        const bsCollapse = new bootstrap.Collapse(navbarCollapse);
                        bsCollapse.hide();
                    }
                });
            });
        }
    };

    // ===========================================
    // LAZY LOADING
    // ===========================================

    SSBCoach.components.lazyLoad = {
        init: function() {
            const lazyImages = document.querySelectorAll('img[data-src]');
            
            if ('IntersectionObserver' in window) {
                const imageObserver = new IntersectionObserver(function(entries, observer) {
                    entries.forEach(function(entry) {
                        if (entry.isIntersecting) {
                            const img = entry.target;
                            img.src = img.dataset.src;
                            img.classList.remove('lazy');
                            imageObserver.unobserve(img);
                        }
                    });
                });

                lazyImages.forEach(function(img) {
                    imageObserver.observe(img);
                });
            } else {
                // Fallback for browsers without IntersectionObserver
                lazyImages.forEach(function(img) {
                    img.src = img.dataset.src;
                });
            }
        }
    };

    // ===========================================
    // INITIALIZATION
    // ===========================================

    // Initialize when DOM is ready
    document.addEventListener('DOMContentLoaded', function() {
        // Initialize all components
        SSBCoach.components.forms.init();
        SSBCoach.components.search.init();
        SSBCoach.components.theme.init();
        SSBCoach.components.navigation.init();
        SSBCoach.components.lazyLoad.init();

        // Load test progress if on a test page
        if (document.getElementById('test-form')) {
            SSBCoach.components.tests.loadProgress();
            
            // Save progress periodically
            setInterval(function() {
                SSBCoach.components.tests.saveProgress();
            }, 30000); // Save every 30 seconds
        }

        // Track page view
        SSBCoach.analytics.trackPageView();

        // Global error handling
        window.addEventListener('error', function(e) {
            console.error('Global error:', e.error);
            SSBCoach.utils.showToast('An unexpected error occurred', 'error');
        });

        // Service worker registration (for PWA features)
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.register('/sw.js').catch(function(error) {
                console.log('Service worker registration failed:', error);
            });
        }

        console.log('✅ SSB Coach 1A initialized successfully!');
    });

    // ===========================================
    // GLOBAL EVENT HANDLERS
    // ===========================================

    // Handle click events for analytics tracking
    document.addEventListener('click', function(e) {
        const target = e.target.closest('[data-track]');
        if (target) {
            const action = target.dataset.track;
            const label = target.dataset.label || target.textContent.trim();
            SSBCoach.analytics.trackAction(action, 'click', label);
        }
    });

    // Handle form submissions for analytics
    document.addEventListener('submit', function(e) {
        const form = e.target;
        if (form.dataset.track) {
            SSBCoach.analytics.trackAction(form.dataset.track, 'form_submit', form.action);
        }
    });

})();