document.addEventListener("DOMContentLoaded", () => {
  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
      const cookies = document.cookie.split(";");
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === name + "=") {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }

  const csrftoken = getCookie("csrftoken");
  const cartCounter = document.getElementById("cart-counter");
  const messagesContainer = document.getElementById("messages-container");

  function showAlert(text, type = "success") {
    if (!messagesContainer) return;

    const alertDiv = document.createElement("div");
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

  // 1. Добавление товаров в корзину из каталога и карточки товара
  const addButtons = document.querySelectorAll(".js-add-to-cart");

  addButtons.forEach((button) => {
    button.addEventListener("click", async () => {
      const url = button.dataset.url;
      const originalText = button.textContent;

      button.disabled = true;
      button.textContent = "Добавляем...";

      try {
        const response = await fetch(url, {
          method: "POST",
          headers: {
            "X-CSRFToken": csrftoken,
            "X-Requested-With": "XMLHttpRequest",
          },
        });

        const data = await response.json();

        if (!response.ok) {
          showAlert(data.message || "Недостаточно товара на складе", "warning");
          button.disabled = false;
          button.textContent = originalText;
          return;
        }

        if (data.status === "ok") {
          if (cartCounter) {
            cartCounter.textContent = data.total_items;
            cartCounter.classList.add("bump");
            setTimeout(() => cartCounter.classList.remove("bump"), 300);
          }

          document
            .querySelectorAll(`.stock-label-${data.product_id}`)
            .forEach((el) => {
              if (data.remaining_stock > 0) {
                el.textContent = `✅ В наличии: ${data.remaining_stock} шт.`;
              } else {
                el.textContent = "❌ Нет в наличии";
                el.style.color = "#c62828";
              }
            });

          if (data.remaining_stock <= 0) {
            document
              .querySelectorAll(
                `.js-add-to-cart[data-product-id="${data.product_id}"]`,
              )
              .forEach((btn) => {
                btn.disabled = true;
                btn.textContent = "Закончился";
                btn.style.backgroundColor = "#ccc";
                btn.style.cursor = "not-allowed";
              });
          } else {
            button.disabled = false;
            button.textContent = originalText;
          }

          showAlert(data.message, "success");
        }
      } catch (error) {
        console.error(error);
        showAlert(
          "Не удалось добавить товар в корзину. Попробуйте обновить страницу.",
          "error",
        );
        button.disabled = false;
        button.textContent = originalText;
      }
    });
  });

  // 2. Мгновенное изменение количества (+, -, удалить) на странице самой корзины
  const updateButtons = document.querySelectorAll(".js-cart-update");

  updateButtons.forEach((btn) => {
    btn.addEventListener("click", async () => {
      const url = btn.dataset.url;
      const productId = btn.dataset.productId;
      btn.disabled = true;

      try {
        const response = await fetch(url, {
          method: "POST",
          headers: {
            "X-CSRFToken": csrftoken,
            "X-Requested-With": "XMLHttpRequest",
          },
        });

        const data = await response.json();

        if (data.status === "warning" && data.message) {
          showAlert(data.message, "warning");
          btn.disabled = false;
          return;
        }

        if (cartCounter) {
          cartCounter.textContent = data.total_items;
        }

        if (data.removed) {
          const row = document.getElementById(`cart-row-${productId}`);
          if (row) row.remove();
        } else {
          const qtyEl = document.getElementById(`item-qty-${productId}`);
          const subEl = document.getElementById(`item-subtotal-${productId}`);
          if (qtyEl) qtyEl.textContent = data.item_qty;
          if (subEl) subEl.textContent = `${data.item_subtotal} руб.`;
        }

        const summaryCount = document.getElementById("cart-summary-count");
        const totalPriceEl = document.getElementById("cart-total-price");
        if (summaryCount) summaryCount.textContent = data.total_items;
        if (totalPriceEl) totalPriceEl.textContent = data.total_price;

        if (data.total_items === 0) {
          const listEl = document.getElementById("cart-items-list");
          const summaryBox = document.getElementById("cart-summary-box");
          const clearForm = document.getElementById("cart-clear-form");
          if (listEl) listEl.remove();
          if (summaryBox) summaryBox.remove();
          if (clearForm) clearForm.remove();

          const container = document.getElementById("cart-page-container");
          if (container) {
            container.insertAdjacentHTML(
              "beforeend",
              `
              <div class="profile-info-card" style="text-align: center;">
                <p style="font-size: 16px; margin-bottom: 16px;">Ваша корзина пока пуста.</p>
                <a href="/products/" class="btn-primary">Перейти в каталог БАДов</a>
              </div>
            `,
            );
          }
        }
      } catch (error) {
        console.error(error);
        showAlert("Ошибка при обновлении корзины.", "error");
      } finally {
        btn.disabled = false;
      }
    });
  });
});
