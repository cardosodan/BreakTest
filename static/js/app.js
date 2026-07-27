// Sistema de sincronização em tempo real entre páginas

class TestSync {
    constructor() {
        this.listeners = [];
        this.initStorageListener();
    }

    // Inicializar listener de storage para comunicação entre abas
    initStorageListener() {
        window.addEventListener('storage', (e) => {
            if (e.key === 'testUpdate') {
                const data = JSON.parse(e.newValue);
                this.notifyListeners(data);
            }
        });
    }

    // Notificar outras abas sobre atualização
    notifyUpdate(data) {
        localStorage.setItem('testUpdate', JSON.stringify({
            timestamp: Date.now(),
            ...data
        }));
    }

    // Adicionar listener para atualizações
    onUpdate(callback) {
        this.listeners.push(callback);
    }

    // Notificar listeners locais
    notifyListeners(data) {
        this.listeners.forEach(cb => cb(data));
    }
}

const testSync = new TestSync();

// Funções utilitárias globais
function formatDate(dateString) {
    if (!dateString) return '-';
    return new Date(dateString).toLocaleString('pt-BR');
}

function formatNumber(num) {
    return num.toString().replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '.');
}

function showNotification(message, type = 'info') {
    // Remover notificações existentes
    const existing = document.querySelectorAll('.notification');
    existing.forEach(n => n.remove());

    const notif = document.createElement('div');
    notif.className = `notification notification-${type}`;
    notif.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        color: white;
        font-weight: 500;
        z-index: 10000;
        animation: slideIn 0.3s ease;
        background: ${type === 'success' ? '#27ae60' : type === 'error' ? '#e74c3c' : '#104378'};
    `;
    notif.textContent = message;
    document.body.appendChild(notif);

    setTimeout(() => {
        notif.style.opacity = '0';
        notif.style.transform = 'translateX(100%)';
        setTimeout(() => notif.remove(), 300);
    }, 3000);
}

// Atualizar dados em todas as páginas
function refreshAllPages() {
    testSync.notifyUpdate({action: 'refresh'});
}

// Inicialização comum
document.addEventListener('DOMContentLoaded', function() {
    console.log('Sistema de Ensaios Destrutivos - Iniciado');

    // Adicionar estilos de animação
    const style = document.createElement('style');
    style.textContent = `
        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
    `;
    document.head.appendChild(style);
});
