const products = document.querySelector("#products");
const reviews = document.querySelector("#reviews");
let selected = null;

async function search(text) {
  const response = await fetch("/api/products?q=" + encodeURIComponent(text));
  const items = await response.json();
  products.replaceChildren(
    ...items.map((item) => {
      const row = document.createElement("li");
      row.textContent = `${item.name} ${item.price}`;
      row.onclick = () => choose(item);
      return row;
    })
  );
}

async function choose(item) {
  selected = item;
  const response = await fetch(`/api/products/${item.id}/reviews`);
  const items = await response.json();
  reviews.innerHTML = items.map((r) => `<p><b>${r.author}</b> ${r.body}</p>`).join("");
}

document.querySelector("#search").addEventListener("input", (event) => search(event.target.value));

document.querySelector("#buy").addEventListener("click", async () => {
  const response = await fetch("/api/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ productId: selected.id, quantity: 1, total: selected.price }),
  });
  const order = await response.json();
  location.href = "/order.html?id=" + order.id;
});

if (localStorage.getItem("role") === "admin") {
  document.querySelector("#admin").hidden = false;
}
