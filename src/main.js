import "./styles.css";
import { wordmark } from "./brand.js";
import { collection, productIds } from "./catalog.js";
import { preorderMailbox, productStudio, repoUrl } from "./contact.js";

const $ = (selector) => document.querySelector(selector);
const image = (name) => `./images/${name}`;
const iconPaths = {
  external: '<path d="M7 17 17 7M8 7h9v9"/>',
  cube: '<path d="m3 7 9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5m-9 5v10"/>',
  plus: '<path d="M5 12h14M12 5v14"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  menu: '<path d="M3 7h18M3 12h18M3 17h18"/>',
  globe:
    '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
  reset: '<path d="M4 5v5h5m-5 0a8 8 0 1 1 .7 7"/>',
};
const icon = (key, size = 17) =>
  `<svg aria-hidden="true" viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">${iconPaths[key]}</svg>`;
const storedLanguage = () => {
  try {
    return localStorage.getItem("piglo-language");
  } catch {
    return null;
  }
};
let lang = storedLanguage() === "zh" ? "zh" : "en";
const tr = (en, zh) => (lang === "zh" ? zh : en);
const t = (pair) => pair[lang === "en" ? 0 : 1];
const dialog = $("#site-dialog");
let viewer,
  dialogOwner,
  renderVersion = 0;
const slug = () => location.hash.slice(1);
const currentProduct = () => {
  const [route, id] = slug().split("/");
  return route === "product" && Object.hasOwn(collection, id) ? id : null;
};
const brand = () =>
  `<a class="brand" href="#home" aria-label="${tr("PIGLO home", "PIGLO 首页")}">${wordmark}</a>`;
const btn = (label, other = "") =>
  `<button class="btn dark" data-order="${other}">${label}</button>`;
const navLinks = () =>
  `<a href="#collection">${tr("Collection", "产品系列")}</a><a href="#philosophy">${tr("Our philosophy", "设计理念")}</a><a href="${productStudio}" target="_blank" rel="noopener">${tr("Product Studio", "交互工作室")} ${icon("external", 12)}</a>`;

function chrome() {
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  $("#skip").textContent = tr("Skip to content", "跳至内容");
  $("#masthead").innerHTML =
    `<div class="nav-inner">${brand()}<nav id="main-nav" aria-label="${tr("Main navigation", "主导航")}">${navLinks()}</nav><div class="nav-end"><button class="language" data-language aria-label="${tr("切换至中文", "Switch to English")}">${icon("globe", 15)} ${tr("中文", "EN")}</button>${btn(tr("Pre-order", "预售意向"))}<button id="menu-toggle" aria-label="${tr("Toggle menu", "展开或收起菜单")}" aria-expanded="false" aria-controls="main-nav">${icon("menu")}</button></div></div>`;
  $("#footer").innerHTML =
    `<div class="foot-top">${brand()}<span>${tr("Clean Brushes. Create Freely.", "洗净画笔，自在创作。")}</span></div><nav aria-label="${tr("Footer navigation", "页尾导航")}">${navLinks()}<button data-order="">${tr("Pre-order inquiry", "预售咨询")}</button></nav>`;
}
const eyebrow = (text) =>
  `<p class="eyebrow"><i aria-hidden="true"></i>${text}</p>`;
function productCard(id) {
  const product = collection[id];
  return `<a class="product-card" href="#product/${id}"><div class="card-photo"><img src="${image(id + ".webp")}" alt="${t(product.name)}" width="800" height="600" loading="lazy"><span class="open-icon">${icon("plus", 16)}</span></div><div class="card-info"><h3>${t(product.name)}</h3><p>${t(product.short)}</p></div></a>`;
}
function home() {
  return `<section class="hero" aria-labelledby="hero-heading">
  <picture class="hero-art"><source media="(max-width:700px)" srcset="${image("hero-mobile.webp")}"><img src="${image("hero.webp")}" width="2000" height="1000" fetchpriority="high" alt="${tr("PIGLO Brush Cleaner with a brush in its rinse well on the studio worktable", "画室工作台上，画笔插入 PIGLO 清洗设备")}" /></picture>
  <div class="hero-copy">${eyebrow(tr("PIGLO Brush Cleaner", "PIGLO 智能画笔清洗设备"))}<h1 id="hero-heading">${tr("Clean Brushes.<br><em>Create Freely.</em>", "洗净画笔。<br><em>自在创作。</em>")}</h1><p class="hero-description">${tr("A considered home for water, pigment and the brush in your hand.", "给水、颜料和手中的画笔，一个井然有序的去处。")}</p><div class="actions"><a class="btn dark" href="#product/cleaner">${tr("Discover Brush Cleaner", "了解画笔清洗设备")}</a><a class="text-link" href="#collection">${tr("View collection", "浏览产品系列")}</a></div></div>
 </section>
 <section id="collection" class="collection wrap"><div class="section-title"><div>${eyebrow(tr("PIGLO art tools", "PIGLO 绘画工具"))}<h2>${tr("The studio collection.", "画室系列。")}</h2></div><p>${tr("Four tools for the artist’s worktable.", "为画家的工作台设计的四件工具。")}</p></div><div class="cards">${productIds.map(productCard).join("")}</div></section>
 <section id="philosophy" class="philosophy"><div class="philosophy-photo"><img src="${image("studio-gesture.jpg")}" width="1536" height="1024" loading="lazy" alt="${tr("A painter lays a blue watercolor shadow beside a pear on textured paper", "画家在纸上的梨旁落下一笔蓝色水彩阴影")}"></div><div class="philosophy-copy">${eyebrow(tr("Our philosophy", "设计理念"))}<h2>${tr("The hand<br>comes <em>first.</em>", "从手上的<br><em>感觉出发。</em>")}</h2><p>${tr("A brush flexes. Wet colors meet. Paper catches a line. These are the parts of painting we want to keep exactly as they feel.", "笔锋弯曲，湿颜料相遇，纸纹接住线条。这些真实的触感，是我们希望保留下来的绘画体验。")}</p><p>${tr("PIGLO starts with the work around each gesture. Rinsing the brush, holding a color reference, keeping a sheet in place. Each tool gives one of those tasks a considered home.", "PIGLO 关注落笔前后的细节：清洗画笔、留住参考色、固定一张纸。我们让每件工具承接其中一项工作，把注意力留给画面。")}</p></div></section>
 <section class="interest wrap"><div>${eyebrow(tr("Pre-order inquiries", "预售咨询"))}<h2>${tr("Bring PIGLO to your studio.", "让 PIGLO 走进你的画室。")}</h2><p>${tr("Tell us which tool interests you. We’re taking inquiries ahead of release.", "告诉我们你感兴趣的工具。产品发布前，我们开放预售意向咨询。")}</p></div>${btn(tr("Register interest", "登记意向"))}</section>`;
}
function productPage(id) {
  const p = collection[id];
  const label = t(p.name);
  return `<section class="product-page wrap"><a class="back-link" href="#collection">${tr("Collection", "产品系列")}</a><span class="crumb"> / ${label}</span>
 <div class="product-hero"><div class="product-visual"><img src="${image(id + ".webp")}" width="880" height="660" fetchpriority="high" alt="${label}"><button data-model="${id}" class="model-chip">${icon("cube", 16)} ${tr("View in 3D", "查看三维模型")}</button></div><div class="product-copy">${eyebrow(tr("PIGLO studio collection", "PIGLO 画室系列"))}<h1>${label}<span>.</span></h1><h2>${t(p.short)}</h2><p>${t(p.intro)}</p><div class="actions">${btn(tr("Pre-order inquiry", "预售咨询"), id)}${id === "cleaner" ? `<a class="text-link" href="${productStudio}#cycle" target="_blank" rel="noopener">${tr("See the cleaning cycle", "观看清洗演示")} ${icon("external", 13)}</a>` : ""}</div><small class="product-status">${tr("Concept preview · Pre-order interest only", "概念展示 · 开放预售意向登记")}</small></div></div></section>
 <section class="detail-section wrap"><div>${eyebrow(tr("Design details", "设计细节"))}<h2>${t(p.detailTitle)}</h2><p>${t(p.detail)}</p></div><img src="${image(id + "-detail.webp")}" width="900" height="600" loading="lazy" alt="${t(p.detailTitle)}"></section>
 <section class="feature-grid wrap" aria-label="${tr("Product features", "产品特点")}">${p.features.map(([heading, body]) => `<div><h3>${t(heading)}</h3><p>${t(body)}</p></div>`).join("")}</section>
 <section class="other-products wrap"><div class="section-title"><h2>${tr("More from the studio.", "更多画室工具。")}</h2><a class="text-link" href="#collection">${tr("Full collection", "全部产品")}</a></div><div class="cards three">${productIds
   .filter((key) => key !== id)
   .map(productCard)
   .join("")}</div></section>`;
}
function scrollToSection() {
  const target = ["collection", "philosophy"].includes(slug())
    ? document.getElementById(slug())
    : null;
  if (target) target.scrollIntoView({ block: "start" });
  else window.scrollTo({ top: 0 });
}
function render(scroll = true) {
  if (dialog.open) dialog.close();
  const id = currentProduct();
  chrome();
  $("#content").innerHTML = id ? productPage(id) : home();
  document.title = id
    ? `PIGLO — ${t(collection[id].name)}`
    : tr("PIGLO — The Studio Collection", "PIGLO — 画室系列");
  const active = id ? "collection" : slug();
  document.querySelectorAll("#main-nav a").forEach((a) => {
    if (a.hash === "#" + active) a.setAttribute("aria-current", "location");
  });
  if (scroll) scrollToSection();
  if (slug() === "preorder" || slug().startsWith("preorder/"))
    openOrder(slug().split("/")[1]);
}
const closeButton = () =>
  `<button class="close" data-close aria-label="${tr("Close", "关闭")}">${icon("close", 20)}</button>`;
function showModal(body, kind) {
  if (dialog.open) dialog.close();
  dialogOwner = document.activeElement;
  dialog.className = kind;
  dialog.innerHTML = body;
  dialog.setAttribute("aria-labelledby", "dialog-title");
  dialog.showModal();
  document.documentElement.classList.add("modal-open");
}
function openOrder(id) {
  const byEmail = Boolean(preorderMailbox);
  showModal(
    `${closeButton()}${eyebrow(tr("PIGLO Studio", "PIGLO 画室系列"))}<h2 id="dialog-title">${tr("Pre-order inquiry.", "预售意向咨询。")}</h2>
 <p class="form-intro">${tr("Tell us which tool you’re interested in. There is no payment or purchase commitment.", "选择你感兴趣的工具。此处仅登记咨询，无需付款。")}</p>
 <form id="inquiry"><label for="interest-product">${tr("Product", "产品")}</label><select required id="interest-product"><option value="">${tr("Choose a product", "选择一款产品")}</option>${productIds.map((key) => `<option value="${key}" ${key === id ? "selected" : ""}>${t(collection[key].name)}</option>`).join("")}</select><label for="interest-note">${tr("Your note", "留言")} <span>${tr("(optional)", "（选填）")}</span></label><textarea id="interest-note" maxlength="900" rows="3" placeholder="${tr("What would you like to know about this tool?", "关于这款产品，你想了解什么？")}"></textarea>
 <p class="channel-note">${byEmail ? tr("Your inquiry will open in your email app. Review it and send it to the PIGLO team.", "意向咨询将通过邮件应用打开，确认后即可发给 PIGLO 团队。") : tr("Inquiries currently open as public GitHub messages. Leave out email addresses and phone numbers. Sign in to GitHub to post and receive replies.", "当前通过 GitHub 公开留言接收咨询。请勿填写邮箱或电话。登录 GitHub 后可以提交并查看回复。")}</p><button type="submit" class="btn dark wide">${byEmail ? tr("Prepare email", "准备邮件") : tr("Continue to GitHub", "前往 GitHub 留言")}</button><p id="draft-state" class="draft-state" aria-live="polite"></p></form>`,
    "inquiry-dialog",
  );
}
function submitInquiry(event) {
  event.preventDefault();
  const id = $("#interest-product").value;
  if (!Object.hasOwn(collection, id)) return;
  const name = collection[id].name[0],
    note = $("#interest-note").value.trim();
  const title = `Pre-order inquiry — PIGLO ${name}`;
  const body =
    tr(
      `I’m interested in the PIGLO ${name}. I’d like to hear about pre-order availability.`,
      `我对 PIGLO ${t(collection[id].name)} 感兴趣，希望了解预售信息。`,
    ) + (note ? "\n\n" + note : "");
  let href;
  if (preorderMailbox)
    href = `mailto:${preorderMailbox}?subject=${encodeURIComponent(title)}&body=${encodeURIComponent(body)}`;
  else {
    const url = new URL(repoUrl + "/issues/new");
    url.searchParams.set("title", title);
    url.searchParams.set("body", body);
    href = url.href;
  }
  if (preorderMailbox) window.location.assign(href);
  else window.open(href, "_blank", "noopener,noreferrer");
  const state = $("#draft-state");
  state.textContent = tr(
    "Draft prepared. Review and send it in ",
    "草稿已准备好，请在",
  );
  const link = document.createElement("a");
  link.href = href;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = preorderMailbox
    ? tr("your email app", "邮件应用中确认发送")
    : tr("GitHub", "GitHub 中确认提交");
  state.append(link, lang === "zh" ? "。" : ".");
}
async function openModel(id) {
  if (!Object.hasOwn(collection, id)) return;
  const token = ++renderVersion;
  showModal(
    `${closeButton()}<div class="model-top">${eyebrow(tr("Product study", "产品模型"))}<h2 id="dialog-title">${t(collection[id].name)}</h2></div><div class="model-stage"><p role="status">${tr("Loading model…", "正在加载模型…")}</p></div><div class="model-controls"><span>${tr("Drag to rotate · Pinch or scroll to zoom", "拖动旋转 · 双指或滚轮缩放")}</span><button data-reset class="outline-btn">${icon("reset", 14)} ${tr("Reset view", "恢复视角")}</button></div>`,
    "model-dialog",
  );
  try {
    const { createViewer } = await import("./model-viewer.js");
    if (!dialog.open || token !== renderVersion) return;
    const scene = await createViewer($(".model-stage"), id);
    if (!dialog.open || token !== renderVersion) {
      scene.dispose();
      return;
    }
    viewer = scene;
    $(".model-stage p")?.remove();
    $(".model-stage").dataset.loaded = "true";
  } catch (error) {
    if (!dialog.open || token !== renderVersion) return;
    console.warn("Model preview unavailable", error);
    $(".model-stage").innerHTML =
      `<img src="${image(id + ".webp")}" alt="${t(collection[id].name)}"><p>${tr("Interactive 3D unavailable.", "当前无法显示交互模型。")} <a href="./models/${id}.glb" download>${tr("Download model", "下载模型")}</a></p>`;
    dialog.querySelector("[data-reset]").disabled = true;
  }
}
dialog.addEventListener("close", () => {
  renderVersion++;
  viewer?.dispose();
  viewer = null;
  document.documentElement.classList.remove("modal-open");
  if (dialogOwner?.isConnected) dialogOwner.focus({ preventScroll: true });
  if (slug() === "preorder" || slug().startsWith("preorder/"))
    history.replaceState(null, "", "#home");
});
dialog.addEventListener("click", (e) => {
  if (e.target !== dialog) return;
  const b = dialog.getBoundingClientRect();
  if (
    e.clientX < b.left ||
    e.clientX > b.right ||
    e.clientY < b.top ||
    e.clientY > b.bottom
  )
    dialog.close();
});
document.addEventListener("submit", (e) => {
  if (e.target.id === "inquiry") submitInquiry(e);
});
document.addEventListener("click", (e) => {
  const el = e.target.closest("button,a");
  if (!el) return;
  if (el.id === "menu-toggle") {
    const open = $("#main-nav").classList.toggle("open");
    el.setAttribute("aria-expanded", String(open));
    return;
  }
  if (el.matches("[data-language]")) {
    lang = lang === "en" ? "zh" : "en";
    try {
      localStorage.setItem("piglo-language", lang);
    } catch {}
    render(false);
    return;
  }
  if (el.matches("[data-close]")) {
    dialog.close();
    return;
  }
  if (el.matches("[data-order]")) {
    openOrder(el.dataset.order);
    return;
  }
  if (el.dataset.model) {
    openModel(el.dataset.model);
    return;
  }
  if (el.matches("[data-reset]")) {
    viewer?.reset();
    return;
  }
  if (el.id === "skip") {
    e.preventDefault();
    $("#content").focus();
    return;
  }
  if (el.matches('a[href^="#"]') && el.hash === location.hash) {
    e.preventDefault();
    render();
  }
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && $("#main-nav").classList.contains("open")) {
    $("#main-nav").classList.remove("open");
    $("#menu-toggle").setAttribute("aria-expanded", "false");
    $("#menu-toggle").focus();
  }
});
window.addEventListener("hashchange", () => render());
render();
