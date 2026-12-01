import { api } from "./api.js";

const PAGE_SIZE = 8;
const state = { page: 1, filters: { category_id: "", min_price: "", max_price: "", search: "" },
  categories: [], products: [], cart: new Map(), currentDetail: null };
const $ = (id) => document.getElementById(id);
const money = (value) => new Intl.NumberFormat("ru-RU", { style: "currency", currency: "RUB", maximumFractionDigits: 0 }).format(value);

function makeElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

async function loadCategories() {
  state.categories = await api.categories();
  for (const select of [$("categoryFilter"), $("productCategory")]) {
    const first = select === $("categoryFilter") ? "Все категории" : "Выберите категорию";
    select.replaceChildren(new Option(first, ""));
    state.categories.forEach((category) => select.add(new Option(category.name, category.id)));
  }
}

async function loadProducts() {
  const result = await api.products({ ...state.filters, page: state.page, per_page: PAGE_SIZE });
  state.products = result.items;
  $("resultCount").textContent = `${result.total} товаров найдено`;
  renderProducts();
  renderPagination(result.pages);
}

function renderProducts() {
  const grid = $("productGrid");
  grid.replaceChildren();
  if (!state.products.length) {
    grid.append(makeElement("div", "empty", "По вашему запросу ничего не найдено. Попробуйте изменить фильтры."));
    return;
  }
  state.products.forEach((product) => {
    const card = makeElement("article", "product-card");
    const visual = makeElement("div", "product-visual", product.name.trim().slice(0, 1).toUpperCase());
    const content = makeElement("div", "product-content");
    content.append(makeElement("span", "category-tag", product.category_name || categoryName(product.category_id)));
    content.append(makeElement("h3", "product-name", product.name));
    content.append(makeElement("p", "product-description", product.description || "Описание пока не добавлено."));
    const meta = makeElement("div", "product-meta");
    meta.append(makeElement("strong", "price", money(product.price)));
    meta.append(makeElement("span", `stock${product.stock === 0 ? " out" : ""}`,
      product.stock > 0 ? `В наличии: ${product.stock}` : "Нет в наличии"));
    content.append(meta);
    const actions = makeElement("div", "card-actions");
    const details = makeElement("button", "secondary-button", "Подробнее");
    details.type = "button"; details.addEventListener("click", () => showDetails(product));
    const add = makeElement("button", "primary-button", "В корзину");
    add.type = "button"; add.disabled = product.stock === 0;
    add.addEventListener("click", () => addToCart(product));
    const edit = makeElement("button", "small-icon", "✎");
    edit.type = "button"; edit.title = "Редактировать"; edit.setAttribute("aria-label", `Редактировать ${product.name}`);
    edit.addEventListener("click", () => openProductForm(product));
    const remove = makeElement("button", "small-icon", "×");
    remove.type = "button"; remove.title = "Удалить"; remove.setAttribute("aria-label", `Удалить ${product.name}`);
    remove.addEventListener("click", () => removeProduct(product));
    actions.append(details, add, edit, remove); content.append(actions);
    card.append(visual, content); grid.append(card);
  });
}
function categoryName(id) { return state.categories.find((item) => item.id === id)?.name || "Категория"; }

function renderPagination(pages) {
  const nav = $("pagination"); nav.replaceChildren();
  if (pages <= 1) return;
  for (let page = 1; page <= pages; page++) {
    const button = makeElement("button", `page-button${page === state.page ? " active" : ""}`, String(page));
    button.type = "button"; button.setAttribute("aria-label", `Страница ${page}`);
    button.addEventListener("click", async () => { state.page = page; await loadProducts(); });
    nav.append(button);
  }
}
function applyFilters() {
  const min = $("minPrice").value.trim(), max = $("maxPrice").value.trim();
  if ((min && Number(min) < 0) || (max && Number(max) < 0)) return alert("Цена не может быть отрицательной.");
  if (min && max && Number(min) > Number(max)) return alert("Цена «От» не может превышать цену «До».");
  state.filters = { category_id: $("categoryFilter").value, min_price: min, max_price: max, search: $("searchInput").value.trim() };
  state.page = 1; loadProducts().catch(showError);
}
function showDetails(product) {
  state.currentDetail = product;
  $("detailName").textContent = product.name;
  $("detailCategory").textContent = categoryName(product.category_id);
  $("detailDescription").textContent = product.description || "Описание отсутствует.";
  $("detailPrice").textContent = money(product.price);
  $("detailStock").textContent = product.stock > 0 ? `Остаток: ${product.stock} шт.` : "Нет в наличии";
  $("detailsDialog").showModal();
}
function openProductForm(product = null) {
  $("productForm").reset(); $("formError").textContent = "";
  $("formTitle").textContent = product ? "Редактировать товар" : "Новый товар";
  $("productId").value = product?.id || "";
  $("productName").value = product?.name || "";
  $("productCategory").value = product?.category_id || "";
  $("productPrice").value = product?.price ?? "";
  $("productStock").value = product?.stock ?? "";
  $("productDescription").value = product?.description || "";
  $("productDialog").showModal();
}
async function saveProduct(event) {
  event.preventDefault();
  const data = { name: $("productName").value.trim(), category_id: Number($("productCategory").value),
    price: Number($("productPrice").value), stock: Number($("productStock").value),
    description: $("productDescription").value.trim() };
  if (!data.name || !Number.isFinite(data.price) || data.price < 0 ||
      !Number.isInteger(data.stock) || data.stock < 0 || !data.category_id) {
    $("formError").textContent = "Проверьте поля: цена и остаток не могут быть отрицательными.";
    return;
  }
  try {
    const id = $("productId").value;
    if (id) await api.updateProduct(id, data); else await api.createProduct(data);
    $("productDialog").close(); await loadProducts();
  } catch (error) { $("formError").textContent = error.message; }
}
async function removeProduct(product) {
  if (!confirm(`Удалить товар «${product.name}»?`)) return;
  try { await api.deleteProduct(product.id); await loadProducts(); }
  catch (error) { showError(error); }
}
function addToCart(product) {
  const current = state.cart.get(product.id) || { product, quantity: 0 };
  if (current.quantity >= product.stock) return alert("Больше единиц этого товара нет на складе.");
  current.quantity += 1; state.cart.set(product.id, current); renderCart();
}
function renderCart() {
  const count = [...state.cart.values()].reduce((sum, item) => sum + item.quantity, 0);
  $("cartCount").textContent = count; const container = $("cartItems"); container.replaceChildren();
  let total = 0;
  if (!count) container.append(makeElement("p", "cart-empty", "Корзина пока пуста."));
  state.cart.forEach(({ product, quantity }) => {
    total += product.price * quantity;
    const line = makeElement("div", "cart-line");
    line.append(makeElement("span", "", `${product.name} × ${quantity}`), makeElement("strong", "", money(product.price * quantity)));
    container.append(line);
  });
  $("cartTotal").textContent = count ? `Итого: ${money(total)}` : "";
}
function showError(error) { alert(error.message || "Не удалось выполнить операцию."); }

$("applyFilters").addEventListener("click", applyFilters);
$("resetFilters").addEventListener("click", () => {
  $("categoryFilter").value = ""; $("minPrice").value = ""; $("maxPrice").value = ""; $("searchInput").value = "";
  applyFilters();
});
$("searchInput").addEventListener("keydown", (event) => { if (event.key === "Enter") applyFilters(); });
$("addProductButton").addEventListener("click", () => openProductForm());
$("productForm").addEventListener("submit", saveProduct);
$("detailEdit").addEventListener("click", () => { $("detailsDialog").close(); openProductForm(state.currentDetail); });
$("cartButton").addEventListener("click", () => $("cartDialog").showModal());
$("clearCart").addEventListener("click", () => { state.cart.clear(); renderCart(); });
document.querySelectorAll("[data-close]").forEach((button) => button.addEventListener("click", () => $(button.dataset.close).close()));

(async function init() {
  try { await loadCategories(); await loadProducts(); renderCart(); }
  catch (error) { showError(error); }
})();
