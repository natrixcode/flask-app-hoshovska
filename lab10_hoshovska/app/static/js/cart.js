async function addToCartAjax(productId) {
  try {
    const response = await fetch(`/cart/ajax/add/${productId}`, {
      method: 'POST', credentials: 'same-origin',
      headers: {'X-Requested-With':'XMLHttpRequest','Accept':'application/json','X-CSRFToken':getCsrfToken()}
    });
    if (response.status === 401) {
      const payload = await response.json().catch(() => ({}));
      window.location.assign(payload.login_url || `/auth/login?next=${encodeURIComponent(window.location.pathname)}`);
      return;
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok || !data.ok) { showToast(data.message || data.error || 'Не вдалося додати товар.', true); return; }
    const count = document.getElementById('cart-count');
    if (count) count.textContent = data.cart_count;
    showToast(`✓ ${data.product || 'Товар'} додано до кошика`);
  } catch (error) {
    console.error('Cart request failed:', error);
    showToast('Не вдалося зв’язатися із сервером. Перевірте підключення.', true);
  }
}
function getCsrfToken() {
  const input = document.querySelector('input[name="csrf_token"]');
  if (input) return input.value;
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta ? meta.content : '';
}
function showToast(message, isError = false) {
  const toast = document.createElement('div');
  toast.className = `toast${isError ? ' toast-error' : ''}`;
  toast.setAttribute('role', 'status'); toast.textContent = message;
  document.body.appendChild(toast);
  requestAnimationFrame(() => toast.classList.add('toast-visible'));
  setTimeout(() => { toast.classList.remove('toast-visible'); setTimeout(() => toast.remove(), 250); }, 2600);
}
