/**
 * Verified Industrial Attachment Placement Board
 * Main JavaScript
 */

document.addEventListener('DOMContentLoaded', function () {

    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) {
                bsAlert.close();
            }
        }, 5000);
    });

    // Confirm before rejecting a placement
    const rejectForms = document.querySelectorAll('form');
    rejectForms.forEach(function (form) {
        form.addEventListener('submit', function (e) {
            const actionSelect = form.querySelector('select[name="action"]');
            if (actionSelect && actionSelect.value === 'reject') {
                if (!confirm('Are you sure you want to reject this placement?')) {
                    e.preventDefault();
                }
            }
        });
    });

    // Add loading state to submit buttons
    const submitButtons = document.querySelectorAll('form button[type="submit"]');
    submitButtons.forEach(function (btn) {
        btn.closest('form').addEventListener('submit', function () {
            btn.disabled = true;
            btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Please wait...';
        });
    });

});