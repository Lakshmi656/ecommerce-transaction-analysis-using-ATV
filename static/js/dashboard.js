document.addEventListener('DOMContentLoaded', () => {
    // Check if we are on the dashboard page
    const dashboardChart = document.getElementById('monthlyRevenueChart');
    if (!dashboardChart) return; // Exit if not on dashboard
    
    // Store chart instances
    const charts = {};

    // Get current theme styling helpers
    function getThemeStyles(theme) {
        const isDark = theme === 'dark';
        return {
            textColor: isDark ? '#94a3b8' : '#475569',
            gridColor: isDark ? 'rgba(255, 255, 255, 0.05)' : 'rgba(0, 0, 0, 0.05)',
            primaryGradientStart: isDark ? 'rgba(129, 140, 248, 0.4)' : 'rgba(99, 102, 241, 0.4)',
            primaryGradientStop: 'rgba(99, 102, 241, 0)',
            accentColor: isDark ? '#2dd4bf' : '#0d9488',
            primaryColor: isDark ? '#818cf8' : '#6366f1'
        };
    }

    let themeStyles = getThemeStyles(document.documentElement.getAttribute('data-theme') || 'dark');

    // Fetch dashboard data
    fetch('/api/data')
        .then(res => res.json())
        .then(data => {
            if (data.error) {
                console.error("No analytics data loaded:", data.error);
                return;
            }
            initDashboardCharts(data);
        })
        .catch(err => console.error("Error loading dashboard data:", err));

    function initDashboardCharts(data) {
        // --- 1. Monthly Revenue & ATV Trend Chart (Dual Axis) ---
        const revCtx = document.getElementById('monthlyRevenueChart').getContext('2d');
        const months = data.monthly_trend.map(d => d.month_key);
        const revenues = data.monthly_trend.map(d => d.total_revenue);
        const monthlyAtv = data.monthly_trend.map(d => d.monthly_atv);

        // Gradient for line fill
        const revGrad = revCtx.createLinearGradient(0, 0, 0, 300);
        revGrad.addColorStop(0, themeStyles.primaryGradientStart);
        revGrad.addColorStop(1, themeStyles.primaryGradientStop);

        charts.monthlyTrend = new Chart(revCtx, {
            type: 'line',
            data: {
                labels: months,
                datasets: [
                    {
                        label: 'Total Revenue ($)',
                        data: revenues,
                        borderColor: themeStyles.primaryColor,
                        backgroundColor: revGrad,
                        fill: true,
                        tension: 0.4,
                        yAxisID: 'y'
                    },
                    {
                        label: 'Average Transaction Value (ATV, $)',
                        data: monthlyAtv,
                        borderColor: themeStyles.accentColor,
                        backgroundColor: 'transparent',
                        borderDash: [5, 5],
                        type: 'line',
                        tension: 0.4,
                        yAxisID: 'yAtv'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { color: themeStyles.textColor, font: { family: 'Plus Jakarta Sans' } }
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false
                    }
                },
                scales: {
                    x: {
                        grid: { color: themeStyles.gridColor },
                        ticks: { color: themeStyles.textColor }
                    },
                    y: {
                        position: 'left',
                        grid: { color: themeStyles.gridColor },
                        ticks: {
                            color: themeStyles.textColor,
                            callback: value => '$' + value.toLocaleString()
                        },
                        title: { display: true, text: 'Total Revenue', color: themeStyles.textColor }
                    },
                    yAtv: {
                        position: 'right',
                        grid: { drawOnChartArea: false },
                        ticks: {
                            color: themeStyles.textColor,
                            callback: value => '$' + value.toLocaleString()
                        },
                        title: { display: true, text: 'ATV ($)', color: themeStyles.textColor }
                    }
                }
            }
        });

        // --- 2. Category-wise Sales Distribution (Donut Chart) ---
        const catCtx = document.getElementById('categorySalesChart').getContext('2d');
        const categories = data.category_sales.map(d => d.category);
        const catRevenues = data.category_sales.map(d => d.total_revenue);

        charts.categorySales = new Chart(catCtx, {
            type: 'doughnut',
            data: {
                labels: categories,
                datasets: [{
                    data: catRevenues,
                    backgroundColor: [
                        '#6366f1', // Indigo
                        '#0d9488', // Teal
                        '#f59e0b', // Amber
                        '#10b981', // Emerald
                        '#ec4899', // Pink
                        '#ef4444'  // Red
                    ],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'right',
                        labels: { color: themeStyles.textColor, font: { family: 'Plus Jakarta Sans' } }
                    },
                    tooltip: {
                        callbacks: {
                            label: context => {
                                const val = context.raw;
                                const pct = ((val / data.kpis.total_revenue) * 100).toFixed(1);
                                return ` ${context.label}: $${val.toLocaleString()} (${pct}%)`;
                            }
                        }
                    }
                },
                cutout: '70%'
            }
        });

        // --- 3. Top 10 Customers (Horizontal Bar Chart) ---
        const custCtx = document.getElementById('topCustomersChart').getContext('2d');
        const topCustNames = data.top_customers.map(d => d.customer_name);
        const topCustSpending = data.top_customers.map(d => d.total_spending);

        charts.topCustomers = new Chart(custCtx, {
            type: 'bar',
            data: {
                labels: topCustNames,
                datasets: [{
                    label: 'Total Spend ($)',
                    data: topCustSpending,
                    backgroundColor: themeStyles.primaryColor,
                    borderRadius: 6
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: context => ` Spend: $${context.raw.toLocaleString()}`
                        }
                    }
                },
                scales: {
                    x: {
                        grid: { color: themeStyles.gridColor },
                        ticks: {
                            color: themeStyles.textColor,
                            callback: value => '$' + value
                        }
                    },
                    y: {
                        grid: { display: false },
                        ticks: { color: themeStyles.textColor }
                    }
                }
            }
        });

        // --- 4. Payment Method Analysis (Pie Chart) ---
        const pmCtx = document.getElementById('paymentMethodChart').getContext('2d');
        const methods = data.payment_method.map(d => d.payment_method);
        const methodRevenues = data.payment_method.map(d => d.total_revenue);

        charts.paymentMethod = new Chart(pmCtx, {
            type: 'pie',
            data: {
                labels: methods,
                datasets: [{
                    data: methodRevenues,
                    backgroundColor: [
                        '#0d9488', // Teal
                        '#6366f1', // Indigo
                        '#f59e0b', // Amber
                        '#ec4899', // Pink
                        '#10b981'  // Emerald
                    ],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'right',
                        labels: { color: themeStyles.textColor, font: { family: 'Plus Jakarta Sans' } }
                    },
                    tooltip: {
                        callbacks: {
                            label: context => ` $${context.raw.toLocaleString()}`
                        }
                    }
                }
            }
        });
    }

    // React to theme changes and dynamically update chart configurations
    window.addEventListener('themechanged', (e) => {
        themeStyles = getThemeStyles(e.detail);
        
        if (charts.monthlyTrend) {
            // Re-create gradient
            const revCtx = document.getElementById('monthlyRevenueChart').getContext('2d');
            const revGrad = revCtx.createLinearGradient(0, 0, 0, 300);
            revGrad.addColorStop(0, themeStyles.primaryGradientStart);
            revGrad.addColorStop(1, themeStyles.primaryGradientStop);

            charts.monthlyTrend.data.datasets[0].backgroundColor = revGrad;
            charts.monthlyTrend.data.datasets[0].borderColor = themeStyles.primaryColor;
            charts.monthlyTrend.data.datasets[1].borderColor = themeStyles.accentColor;
            
            charts.monthlyTrend.options.plugins.legend.labels.color = themeStyles.textColor;
            charts.monthlyTrend.options.scales.x.grid.color = themeStyles.gridColor;
            charts.monthlyTrend.options.scales.x.ticks.color = themeStyles.textColor;
            charts.monthlyTrend.options.scales.y.grid.color = themeStyles.gridColor;
            charts.monthlyTrend.options.scales.y.ticks.color = themeStyles.textColor;
            charts.monthlyTrend.options.scales.y.title.color = themeStyles.textColor;
            charts.monthlyTrend.options.scales.yAtv.ticks.color = themeStyles.textColor;
            charts.monthlyTrend.options.scales.yAtv.title.color = themeStyles.textColor;
            charts.monthlyTrend.update();
        }

        if (charts.categorySales) {
            charts.categorySales.options.plugins.legend.labels.color = themeStyles.textColor;
            charts.categorySales.update();
        }

        if (charts.topCustomers) {
            charts.topCustomers.data.datasets[0].backgroundColor = themeStyles.primaryColor;
            charts.topCustomers.options.scales.x.grid.color = themeStyles.gridColor;
            charts.topCustomers.options.scales.x.ticks.color = themeStyles.textColor;
            charts.topCustomers.options.scales.y.ticks.color = themeStyles.textColor;
            charts.topCustomers.update();
        }

        if (charts.paymentMethod) {
            charts.paymentMethod.options.plugins.legend.labels.color = themeStyles.textColor;
            charts.paymentMethod.update();
        }
    });
});
