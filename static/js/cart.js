document.addEventListener('DOMContentLoaded', () => {
  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
      const cookies = document.cookie.split(';');
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === (name + '=')) {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }

  const csrftoken = getCookie('csrftoken');
  const cartCounter = document.getElementById('cart-counter');
  const messagesContainer = document.getElementById('messages-container');

  function showAlert(text, type = 'success') {
    if (!messagesContainer) return;

    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type}`;
    alertDiv.innerHTML = `
      <span>${text}</span>
      <button type="button" class="alert-close" onclick="this.parentElement.remove();">&times;</button>
    `;
    messagesContainer.appendChild(alertDiv);

    setTimeout(() => {
      alertDiv.remove();
    }, 3500);
  }

  const addButtons = document.querySelectorAll('.js-add-to-cart');

  addButtons.forEach((button) => {
    button.addEventListener('click', async () => {
      const url = button.dataset.url;
      const originalText = button.textContent;

      button.disabled = true;
      button.textContent = 'Добавляем...';

      try {
        const response = await fetch(url, {
          method: 'POST',
          headers: {
            'X-CSRFToken': csrftoken,
            'X-Requested-With': 'XMLHttpRequest',
          },
        });

        const data = await response.json();

        if (!response.ok) {
          showAlert(data.message || 'Недостаточно товара на складе', 'warning');
          button.disabled = false;
          button.textContent = originalText;
          return;
        }

        if (data.status === 'ok') {
          // 1. Обновляем счетчик корзины в шапке
          if (cartCounter) {
            cartCounter.textContent = data.total_items;
            cartCounter.classList.add('bump');
            setTimeout(() => cartCounter.classList.remove('bump'), 300);
          }

          // 2. Мгновенно обновляем текст остатка на складе на странице
          document.querySelectorAll(`.stock-label-${data.product_id}`).forEach((el) => {
            if (data.remaining_stock > 0) {
              el.textContent = `✅ В наличии: ${data.remaining_stock} шт.`;
            } else {
              el.textContent = '❌ Нет в наличии';
              el.style.color = '#c62828';
            }
          });

          // 3. Если остаток стал 0 — блокируем все кнопки этого товара на странице
          if (data.remaining_stock <= 0) {
            document.querySelectorAll(`.js-add-to-cart[data-product-id="${data.product_id}"]`).forEach((btn) => {
              btn.disabled = true;
              btn.textContent = 'Закончился';
              btn.style.backgroundColor = '#ccc';
              btn.style.cursor = 'not-allowed';
            });
          } else {
            button.disabled = false;
            button.textContent = originalText;
          }

          showAlert(data.message, 'success');
        }
      } catch (error) {
        console.error(error);
        showAlert('Не удалось добавить товар в корзину. Попробуйте обновить страницу.', 'error');
        button.disabled = false;
        button.textContent = originalText;
      }
    });
  });
});
