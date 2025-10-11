const form = document.querySelector('form');
        const password = document.getElementById('password');
        const confirmPassword = document.getElementById('confirm-password');
        const errorMessage = document.getElementById('error-message');

        form.addEventListener('submit', function(event) {
            errorMessage.classList.add('hidden');
            if (password.value !== confirmPassword.value) {
                event.preventDefault(); // Stop form submission
                errorMessage.classList.remove('hidden');
                confirmPassword.focus();
                // Add a little shake effect for emphasis
                document.querySelector('.max-w-md').classList.add('animate-shake');
                setTimeout(() => {
                    document.querySelector('.max-w-md').classList.remove('animate-shake');
                }, 500);
            }
        });

        const style = document.createElement('style');
        style.innerHTML = `
            @keyframes shake {
                0%, 100% { transform: translateX(0); }
                10%, 30%, 50%, 70%, 90% { transform: translateX(-5px); }
                20%, 40%, 60%, 80% { transform: translateX(5px); }
            }
            .animate-shake {
                animation: shake 0.5s ease-in-out;
            }
        `;
        document.head.appendChild(style);