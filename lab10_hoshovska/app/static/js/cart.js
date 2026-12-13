async function addToCartAjax(productId) {
  try {
    const res = await fetch(`/cart/ajax/add/${productId}`, {
      method: 'POST',
      headers: {
        'X-Requested-With': 'XMLHttpRequest',
        'X-CSRFToken': getCsrfToken()
      }
    });
    if (res.status === 401) {
      alert('Увійдіть у систему');
      window.location.href = '/auth/login';
      return;
    }
    const data = await res.json();
    if (data.ok) {
      const el = document.getElementById('cart-count');
      if (el) el.textContent = data.cart_count;
      showToast(`✓ ${data.product} додано до кошика`);
    } else {
      alert(data.error || 'Помилка');
    }
  } catch (e) {
    console.error(e);
    alert('Помилка мережі');
  }
}

function getCsrfToken() {
  const input = document.querySelector('input[name="csrf_token"]');
  if (input) return input.value;
  const meta = document.querySelector('meta[name="csrf-token"]');
  if (meta) return meta.content;
  return '';
}

function showToast(text) {
  const div = document.createElement('div');
  div.textContent = text;
  div.style.cssText = 'position:fixed;top:20px;right:20px;padding:12px 20px;background:#28a745;color:white;border-radius:6px;z-index:9999;box-shadow:0 2px 8px rgba(0,0,0,.3);transition:opacity .3s';
  document.body.appendChild(div);
  setTimeout(() => { div.style.opacity = '0'; setTimeout(() => div.remove(), 300); }, 2000);
}
