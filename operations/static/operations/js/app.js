document.addEventListener("DOMContentLoaded", function () {

    // ========================================
    // 1. Form confirmation
    // ========================================

    document.querySelectorAll("form[data-confirm]").forEach(function (form) {

        form.addEventListener("submit", function (event) {

            if (!window.confirm(form.dataset.confirm || "Are you sure?")) {
                event.preventDefault();
            }

        });

    });


    // ========================================
    // 2. Password show and hide
    // ========================================

    document.querySelectorAll(".password-toggle").forEach(function (toggle) {

        toggle.addEventListener("click", function () {

            const passwordInput = document.querySelector(
                toggle.dataset.target
            );

            if (!passwordInput) return;

            const isPassword = passwordInput.type === "password";

            passwordInput.type = isPassword ? "text" : "password";

            // Update accessibility labels
            toggle.setAttribute(
                "aria-label",
                isPassword ? "Hide password" : "Show password"
            );

            toggle.setAttribute(
                "title",
                isPassword ? "Hide password" : "Show password"
            );

            toggle.setAttribute("aria-pressed", String(isPassword));

        });

    });


    // ========================================
    // 3. Mobile sidebar navigation
    // ========================================

    const sidebar = document.getElementById("appSidebar");
    const sidebarToggle = document.getElementById("sidebarToggle");
    const sidebarBackdrop = document.getElementById("sidebarBackdrop");


    // Run only when authenticated layout exists
    if (sidebar && sidebarToggle && sidebarBackdrop) {

        // Open sidebar
        function openSidebar() {

            document.body.classList.add("sidebar-open");

            sidebarToggle.setAttribute("aria-expanded", "true");

            sidebarToggle.setAttribute(
                "aria-label",
                "Close navigation menu"
            );

        }


        // Close sidebar
        function closeSidebar() {

            document.body.classList.remove("sidebar-open");

            sidebarToggle.setAttribute("aria-expanded", "false");

            sidebarToggle.setAttribute(
                "aria-label",
                "Open navigation menu"
            );

        }


        // Hamburger button
        sidebarToggle.addEventListener("click", function () {

            const isOpen = document.body.classList.contains("sidebar-open");

            if (isOpen) {
                closeSidebar();
            } else {
                openSidebar();
            }

        });


        // Close when backdrop is clicked
        sidebarBackdrop.addEventListener("click", closeSidebar);


        // Close after selecting a navigation link
        sidebar.querySelectorAll(".side-link").forEach(function (link) {

            link.addEventListener("click", closeSidebar);

        });


        // Close when Escape key is pressed
        document.addEventListener("keydown", function (event) {

            if (event.key === "Escape") {
                closeSidebar();
            }

        });


        // Close sidebar when returning to desktop layout
        window.addEventListener("resize", function () {

            if (window.innerWidth > 760) {
                closeSidebar();
            }

        });

    }

});
