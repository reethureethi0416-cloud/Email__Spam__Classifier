// SpamShield AI - JavaScript

document.addEventListener("DOMContentLoaded", function () {

    // Form validation
    const forms = document.querySelectorAll("form");

    forms.forEach(function (form) {
        form.addEventListener("submit", function () {
            const button = form.querySelector("button[type='submit']");

            if (button) {
                button.disabled = true;
                button.textContent = "Please wait...";
            }
        });
    });

    // Auto-hide alert messages
    const alerts = document.querySelectorAll(".alert");

    alerts.forEach(function (alert) {
        setTimeout(function () {
            alert.style.opacity = "0";
            alert.style.transition = "opacity 0.5s";

            setTimeout(function () {
                alert.remove();
            }, 500);

        }, 4000);
    });

    // Email text counter
    const emailBox = document.getElementById("email_text");

    if (emailBox) {
        emailBox.addEventListener("input", function () {
            console.log("Email characters:", emailBox.value.length);
        });
    }

});