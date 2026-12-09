/* =========================================================
   STUDENT ATTENDANCE MANAGEMENT SYSTEM
   MAIN JAVASCRIPT
   ========================================================= */

document.addEventListener("DOMContentLoaded", function () {

    /* =====================================================
       SIDEBAR
       ===================================================== */

    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");

    window.toggleSidebar = function () {
        if (!sidebar || !overlay) return;

        sidebar.classList.toggle("open");
        overlay.classList.toggle("show");
    };

    window.closeSidebar = function () {
        if (!sidebar || !overlay) return;

        sidebar.classList.remove("open");
        overlay.classList.remove("show");
    };

    if (overlay) {
        overlay.addEventListener("click", function () {
            closeSidebar();
        });
    }

    /* Close sidebar after clicking a link on mobile */

    if (sidebar) {
        const links = sidebar.querySelectorAll("a");

        links.forEach(function (link) {
            link.addEventListener("click", function () {
                if (window.innerWidth <= 768) {
                    closeSidebar();
                }
            });
        });
    }

    /* Close sidebar with Escape */

    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
            closeSidebar();
        }
    });

    /* =====================================================
       RESPONSIVE SIDEBAR
       ===================================================== */

    window.addEventListener("resize", function () {
        if (window.innerWidth > 768) {
            closeSidebar();
        }
    });


    /* =====================================================
       FLASH MESSAGES
       ===================================================== */

    const flashMessages = document.querySelectorAll(".flash");

    flashMessages.forEach(function (message) {

        setTimeout(function () {

            message.style.transition =
                "opacity 0.4s ease, transform 0.4s ease";

            message.style.opacity = "0";
            message.style.transform = "translateY(-10px)";

            setTimeout(function () {
                message.remove();
            }, 450);

        }, 4500);

    });


    /* =====================================================
       DELETE CONFIRMATION
       ===================================================== */

    const deleteButtons = document.querySelectorAll(
        ".delete-btn, [data-delete]"
    );

    deleteButtons.forEach(function (button) {

        button.addEventListener("click", function (event) {

            const studentName =
                button.dataset.name || "this student";

            const confirmed = window.confirm(
                `Are you sure you want to delete ${studentName}?`
            );

            if (!confirmed) {
                event.preventDefault();
            }

        });

    });


    /* =====================================================
       TABLE SEARCH
       ===================================================== */

    const searchInputs = document.querySelectorAll(
        "[data-table-search]"
    );

    searchInputs.forEach(function (input) {

        const targetSelector =
            input.dataset.tableSearch;

        const table =
            document.querySelector(targetSelector);

        if (!table) return;

        const rows =
            table.querySelectorAll("tbody tr");

        input.addEventListener("input", function () {

            const searchText =
                input.value.toLowerCase().trim();

            rows.forEach(function (row) {

                const rowText =
                    row.textContent.toLowerCase();

                if (rowText.includes(searchText)) {
                    row.style.display = "";
                } else {
                    row.style.display = "none";
                }

            });

        });

    });


    /* =====================================================
       NUMBER ANIMATION
       ===================================================== */

    function animateNumber(element) {

        if (!element) return;

        const text =
            element.textContent.trim();

        const match =
            text.match(/[\d,.]+/);

        if (!match) return;

        const number =
            parseFloat(
                match[0].replace(/,/g, "")
            );

        if (isNaN(number)) return;

        const decimalPart =
            match[0].split(".")[1];

        const decimalPlaces =
            decimalPart
                ? decimalPart.length
                : 0;

        const prefix =
            text.substring(
                0,
                match.index
            );

        const suffix =
            text.substring(
                match.index + match[0].length
            );

        const duration = 800;

        const startTime =
            performance.now();

        function update(currentTime) {

            const elapsed =
                currentTime - startTime;

            const progress =
                Math.min(
                    elapsed / duration,
                    1
                );

            const eased =
                1 - Math.pow(
                    1 - progress,
                    3
                );

            const currentValue =
                number * eased;

            element.textContent =
                prefix +
                currentValue.toFixed(decimalPlaces) +
                suffix;

            if (progress < 1) {
                requestAnimationFrame(update);
            }

        }

        requestAnimationFrame(update);
    }

    const statValues =
        document.querySelectorAll(".stat-value");

    statValues.forEach(function (element) {
        animateNumber(element);
    });


    /* =====================================================
       FORM SUBMIT LOADING
       ===================================================== */

    const forms =
        document.querySelectorAll("form");

    forms.forEach(function (form) {

        form.addEventListener("submit", function () {

            const submitButton =
                form.querySelector(
                    'button[type="submit"]'
                );

            if (!submitButton) return;

            if (
                submitButton.dataset.noLoading ===
                "true"
            ) {
                return;
            }

            if (
                submitButton.dataset.submitting ===
                "true"
            ) {
                return;
            }

            submitButton.dataset.submitting =
                "true";

            submitButton.dataset.originalText =
                submitButton.innerHTML;

            submitButton.innerHTML =
                '<span class="spinner"></span> Processing...';

            submitButton.style.pointerEvents =
                "none";

        });

    });


    /* =====================================================
       MODAL FUNCTIONS
       ===================================================== */

    window.openModal = function (modalId) {

        const modal =
            document.getElementById(modalId);

        if (!modal) return;

        modal.classList.add("show");

        document.body.style.overflow = "hidden";
    };


    window.closeModal = function (modalId) {

        const modal =
            document.getElementById(modalId);

        if (!modal) return;

        modal.classList.remove("show");

        document.body.style.overflow = "";
    };


    /* Close modal when clicking outside */

    const modals =
        document.querySelectorAll(".modal");

    modals.forEach(function (modal) {

        modal.addEventListener("click", function (event) {

            if (event.target === modal) {

                modal.classList.remove("show");

                document.body.style.overflow = "";

            }

        });

    });


    /* =====================================================
       DATE INPUT
       ===================================================== */

    const todayInputs =
        document.querySelectorAll(
            'input[type="date"][data-today]'
        );

    todayInputs.forEach(function (input) {

        if (input.value) return;

        const today = new Date();

        const year =
            today.getFullYear();

        const month =
            String(
                today.getMonth() + 1
            ).padStart(2, "0");

        const day =
            String(
                today.getDate()
            ).padStart(2, "0");

        input.value =
            `${year}-${month}-${day}`;

    });


    /* =====================================================
       PAGE LOAD ANIMATION
       ===================================================== */

    document.body.classList.add("page-loaded");


    /* =====================================================
       KEYBOARD SHORTCUT
       ===================================================== */

    document.addEventListener("keydown", function (event) {

        /* Ctrl + K focuses search */

        if (
            event.ctrlKey &&
            event.key.toLowerCase() === "k"
        ) {

            const search =
                document.querySelector(
                    'input[type="search"], .search-box input'
                );

            if (search) {

                event.preventDefault();

                search.focus();

            }

        }

    });


    /* =====================================================
       CONSOLE MESSAGE
       ===================================================== */

    console.log(
        "Student Attendance Management System loaded successfully."
    );

});