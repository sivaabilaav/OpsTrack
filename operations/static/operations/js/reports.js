document.addEventListener("DOMContentLoaded", function () {

    // Read Django JSON data
    function readChartData(elementId) {
        const element = document.getElementById(elementId);

        if (!element) {
            console.error("Chart data not found:", elementId);
            return [];
        }

        try {
            return JSON.parse(element.textContent);
        } catch (error) {
            console.error("Invalid chart data:", elementId, error);
            return [];
        }
    }

    const requestLabels = readChartData("request-chart-labels");
    const requestData = readChartData("request-chart-data");

    const departmentLabels = readChartData("department-chart-labels");
    const departmentData = readChartData("department-chart-data");

    const expenseLabels = readChartData("expense-chart-labels");
    const expenseData = readChartData("expense-chart-data");

    // Check Chart.js availability
    if (typeof Chart === "undefined") {
        console.error("Chart.js could not be loaded.");
        return;
    }

    Chart.defaults.color = "#718096";
    Chart.defaults.font.family = "Inter, Arial, sans-serif";

    // =====================================
    // 1. MAINTENANCE REQUESTS - DOUGHNUT
    // =====================================

    const requestCanvas = document.getElementById("requestStatusChart");

    if (requestCanvas) {

        new Chart(requestCanvas, {
            type: "doughnut",

            data: {
                labels: requestLabels,

                datasets: [{
                    data: requestData,

                    backgroundColor: [
                        "#D5A64A",
                        "#527FA8",
                        "#9A7777",
                        "#6C91A8",
                        "#648C78"
                    ],

                    borderColor: "#FFFFFF",
                    borderWidth: 3,
                    hoverOffset: 7
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "68%",

                plugins: {
                    legend: {
                        position: "bottom",

                        labels: {
                            usePointStyle: true,
                            pointStyle: "circle",
                            padding: 18
                        }
                    }
                }
            }
        });
    }


    // =====================================
    // 2. ASSETS BY DEPARTMENT - BAR
    // =====================================

    const departmentCanvas = document.getElementById("departmentAssetChart");

    if (departmentCanvas) {

        new Chart(departmentCanvas, {
            type: "bar",

            data: {
                labels: departmentLabels,

                datasets: [{
                    label: "Total Assets",
                    data: departmentData,

                    backgroundColor: "#527FA8",
                    hoverBackgroundColor: "#365F85",

                    borderRadius: 6,
                    maxBarThickness: 48
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,
                indexAxis: "y",

                plugins: {
                    legend: {
                        display: false
                    }
                },

                scales: {
                    x: {
                        beginAtZero: true,

                        ticks: {
                            precision: 0
                        }
                    },

                    y: {
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }


    // =====================================
    // 3. MONTHLY EXPENSES - LINE
    // =====================================

    const expenseCanvas = document.getElementById("monthlyExpenseChart");

    if (expenseCanvas) {

        new Chart(expenseCanvas, {
            type: "line",

            data: {
                labels: expenseLabels,

                datasets: [{
                    label: "Maintenance Expenses",
                    data: expenseData,

                    borderColor: "#527FA8",
                    backgroundColor: "rgba(82, 127, 168, 0.13)",

                    fill: true,
                    tension: 0.35,

                    borderWidth: 3,

                    pointRadius: 5,
                    pointHoverRadius: 7,

                    pointBackgroundColor: "#365F85",
                    pointBorderColor: "#FFFFFF",
                    pointBorderWidth: 2
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                plugins: {
                    legend: {
                        display: false
                    },

                    tooltip: {
                        callbacks: {
                            label: function (context) {
                                return "Expenses: ₹" +
                                    Number(context.parsed.y).toLocaleString("en-IN");
                            }
                        }
                    }
                },

                scales: {
                    y: {
                        beginAtZero: true,

                        ticks: {
                            callback: function (value) {
                                return "₹" +
                                    Number(value).toLocaleString("en-IN");
                            }
                        }
                    },

                    x: {
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }

});
