// Vérifie la disponibilité des heures saisies
document.addEventListener('DOMContentLoaded', function() {
    const hoursInput = document.getElementById('id_weekly_hours');
    const form = document.getElementById('assignment-form');
    const maxHours = parseInt(document.currentScript.getAttribute('data-max-hours')) || 40;

    if (hoursInput && form) {
        hoursInput.addEventListener('change', function() {
            if (parseInt(this.value) > maxHours) {
                alert('Attention : La disponibilité maximale est de ' + maxHours + ' heures par semaine !');
            }
        });

        form.addEventListener('submit', function(e) {
            if (parseInt(hoursInput.value) > maxHours) {
                e.preventDefault();
                alert('Vous ne pouvez pas dépasser la disponibilité de ' + maxHours + ' heures !');
            }
        });
    }
});