/**
 * SIWESpot - Main JavaScript
 */

document.addEventListener('DOMContentLoaded', function () {

    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            try {
                const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
                if (bsAlert) bsAlert.close();
            } catch (e) {}
        }, 5000);
    });

    // Confirm before rejecting a placement
    document.querySelectorAll('form').forEach(function (form) {
        form.addEventListener('submit', function (e) {
            const actionSelect = form.querySelector('select[name="action"]');
            if (actionSelect && actionSelect.value === 'reject') {
                if (!confirm('Are you sure you want to reject this placement?')) {
                    e.preventDefault();
                }
            }
        });
    });

});
