async function logout() {
    try {
        await fetch('/auth/logout', {method: 'POST'});
        window.location.href = '/auth/login';
    } catch (err) {
        console.error(err);
    }
}

// 点击模态框外部关闭
window.onclick = function(event) {
    const modals = document.querySelectorAll('.modal');
    modals.forEach(modal => {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    });
}
