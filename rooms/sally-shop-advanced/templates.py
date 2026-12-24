"""Jinja templates for Sally's Shop Advanced, served through a DictLoader.

Kept in Python so the image stays a handful of files. The look: a small
apothecary-style shop in sage and beeswax, with a plum members' area. The lab
runs on an isolated network, so there are no web fonts or remote images: type is
a system serif stack and every product picture is an inline SVG.
"""

BASE = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}Sally's Shop{% endblock %}</title>
  <style>
    :root {
      --paper: #E8ECE4; --card: #F6F8F3; --ink: #1E2B24; --moss: #3F5E4C;
      --smoke: #5F6C64; --line: #C7D0C3; --wax: #E2B13C; --wax-deep: #B98912;
      --plum: #2A2140; --plum-2: #3B2E52; --gold: #D8B25A; --danger: #A2382B;
      --serif: "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif;
      --sans: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    }
    * { box-sizing: border-box; }
    html { -webkit-text-size-adjust: 100%; }
    body { margin: 0; background: var(--paper); color: var(--ink);
           font: 16px/1.55 var(--sans); }
    a { color: var(--moss); }
    a:hover { color: var(--ink); }
    :focus-visible { outline: 3px solid var(--wax-deep); outline-offset: 2px; }
    img, svg { display: block; }

    .strip { background: var(--moss); color: #E9F0E8; font-size: 14px;
             text-align: center; padding: 7px 16px; }
    .bar { display: flex; align-items: center; gap: 28px; max-width: 1120px;
           margin: 0 auto; padding: 20px 24px; }
    .wordmark { font-family: var(--serif); font-size: 26px; font-weight: 600;
                color: var(--ink); text-decoration: none; letter-spacing: -.3px; }
    .wordmark small { display: block; font-family: var(--sans); font-size: 12px;
                      font-weight: 400; color: var(--smoke); letter-spacing: 0; }
    .nav { display: flex; gap: 22px; margin-left: auto; align-items: center;
           flex-wrap: wrap; }
    .nav a { color: var(--ink); text-decoration: none; font-size: 15px; }
    .nav a:hover, .nav a[aria-current] { text-decoration: underline;
           text-underline-offset: 5px; text-decoration-thickness: 2px; }
    .nav .cart { background: var(--ink); color: var(--paper); padding: 7px 14px;
                 border-radius: 999px; }
    .nav .cart:hover { background: var(--moss); color: #fff; text-decoration: none; }

    main { max-width: 1120px; margin: 0 auto; padding: 8px 24px 80px; }
    h1, h2, h3 { font-family: var(--serif); font-weight: 600; line-height: 1.15;
                 margin: 0; letter-spacing: -.4px; }
    h1 { font-size: clamp(34px, 5vw, 54px); }
    h2 { font-size: 30px; }
    h3 { font-size: 20px; }
    p { margin: 0; }
    .lede { font-size: 18px; color: var(--smoke); max-width: 52ch; }
    .muted { color: var(--smoke); }
    .stack > * + * { margin-top: 14px; }

    .btn { display: inline-flex; align-items: center; justify-content: center;
           gap: 8px; font: 600 15px var(--sans); padding: 12px 22px;
           border-radius: 999px; border: 2px solid var(--ink); cursor: pointer;
           text-decoration: none; background: var(--wax); color: var(--ink);
           white-space: nowrap; }
    .btn:hover { background: var(--wax-deep); color: var(--ink); }
    .btn.ghost { background: transparent; }
    .btn.ghost:hover { background: var(--ink); color: var(--paper); }
    .btn.small { padding: 7px 14px; font-size: 14px; }
    .btn[disabled] { opacity: .45; cursor: not-allowed; }
    .link-btn { background: none; border: 0; padding: 0; font: inherit;
                color: var(--moss); text-decoration: underline; cursor: pointer; }

    .flash { max-width: 1120px; margin: 0 auto 12px; padding: 0 24px; }
    .flash p { padding: 12px 16px; border-radius: 10px; background: var(--card);
               border-left: 5px solid var(--moss); }
    .flash p.error { border-left-color: var(--danger); }

    .panel { background: var(--card); border: 1px solid var(--line);
             border-radius: 18px; padding: 28px; }
    .narrow { max-width: 460px; margin: 40px auto 0; }

    label { display: block; font-size: 14px; font-weight: 600; margin: 18px 0 6px; }
    input, select { width: 100%; font: 16px var(--sans); padding: 11px 12px;
                    border: 1.5px solid var(--line); border-radius: 10px;
                    background: #fff; color: var(--ink); }
    input:focus, select:focus { border-color: var(--moss); outline: none;
                                box-shadow: 0 0 0 3px #3F5E4C33; }
    .error-text { color: var(--danger); margin-top: 14px; }

    /* product art: the tinted "shelf" each illustration sits on */
    .art { border-radius: 16px; display: grid; place-items: center; }
    .art svg { width: 62%; height: auto; }

    footer { border-top: 1px solid var(--line); }
    footer .bar { font-size: 14px; color: var(--smoke); flex-wrap: wrap; gap: 8px 28px; }

    @media (max-width: 720px) {
      .bar { flex-wrap: wrap; gap: 12px; }
      .nav { margin-left: 0; gap: 16px; }
      .panel { padding: 20px; }
    }
    @media (prefers-reduced-motion: no-preference) {
      .flame { transform-origin: 60px 34px; animation: flicker 2.8s ease-in-out infinite; }
      @keyframes flicker { 0%,100% { transform: scale(1) rotate(0); }
                           40% { transform: scale(1.04, .96) rotate(-2deg); }
                           70% { transform: scale(.97, 1.05) rotate(2deg); } }
    }
    {% block style %}{% endblock %}
  </style>
</head>
<body>
  <div class="strip">Poured in small batches in our Bristol workshop. Orders ship within 3 days.</div>
  <header>
    <div class="bar">
      <a class="wordmark" href="/">Sally's Shop<small>candles &amp; soaps, since 2019</small></a>
      <nav class="nav" aria-label="Main">
        <a href="/#shelf">Shop</a>
        <a href="/premium">Members</a>
        {% if user %}
          {% if user.role == 'admin' %}<a href="/admin">Staff</a>{% endif %}
          <a href="/account">{{ user.username }}</a>
          <a href="/logout">Sign out</a>
        {% else %}
          <a href="/login">Sign in</a>
        {% endif %}
        <a class="cart" href="/cart">Cart ({{ cart_count }})</a>
      </nav>
    </div>
  </header>
  {% with messages = get_flashed_messages(with_categories=true) %}
    {% if messages %}
      <div class="flash" role="status">
        {% for category, message in messages %}<p class="{{ category }}">{{ message }}</p>{% endfor %}
      </div>
    {% endif %}
  {% endwith %}
  <main>{% block body %}{% endblock %}</main>
  <footer>
    <div class="bar">
      <span>Sally's Shop, 14 Cotham Hill, Bristol</span>
      <span>Hand-poured, never tested on animals</span>
      <a href="/premium">Become a member</a>
    </div>
  </footer>
</body>
</html>"""

# Inline SVG product illustrations. `kind` is candle, soap or reserve; `c` holds
# the product's two colours (main, shade).
ART = r"""
{% macro art(kind, c) -%}
{% if kind == 'soap' %}
<svg viewBox="0 0 120 120" role="img" aria-hidden="true">
  <ellipse cx="60" cy="98" rx="46" ry="7" fill="#1E2B24" opacity=".12"/>
  <rect x="14" y="40" width="92" height="56" rx="20" fill="{{ c[1] }}"/>
  <rect x="14" y="32" width="92" height="54" rx="20" fill="{{ c[0] }}"/>
  <rect x="22" y="38" width="76" height="40" rx="15" fill="none" stroke="{{ c[1] }}" stroke-width="2.5"/>
  <text x="60" y="66" text-anchor="middle" font-family="Georgia, serif" font-size="20"
        font-style="italic" fill="{{ c[1] }}">Sally</text>
  <circle cx="34" cy="26" r="5" fill="#fff" opacity=".7"/>
  <circle cx="44" cy="18" r="3" fill="#fff" opacity=".6"/>
</svg>
{% else %}
<svg viewBox="0 0 120 150" role="img" aria-hidden="true">
  <ellipse cx="60" cy="140" rx="40" ry="6" fill="#1E2B24" opacity=".12"/>
  <g class="flame">
    <path d="M60 8 C70 22 70 32 60 36 C50 32 50 22 60 8 Z" fill="#F2B544"/>
    <path d="M60 18 C65 26 65 31 60 34 C55 31 55 26 60 18 Z" fill="#FFF3CF"/>
  </g>
  <line x1="60" y1="35" x2="60" y2="47" stroke="#1E2B24" stroke-width="2.5" stroke-linecap="round"/>
  <rect x="22" y="44" width="76" height="94" rx="12"
        fill="{{ '#1B1526' if kind == 'reserve' else '#FFFFFF' }}" opacity=".55"/>
  <rect x="27" y="56" width="66" height="78" rx="8" fill="{{ c[0] }}"/>
  <rect x="27" y="56" width="66" height="9" rx="4" fill="{{ c[1] }}"/>
  <rect x="22" y="44" width="76" height="94" rx="12" fill="none" stroke="#1E2B24" stroke-width="2.5"/>
  {% if kind == 'reserve' %}
  <rect x="34" y="82" width="52" height="34" rx="4" fill="#D8B25A"/>
  <path d="M60 89 l3 7 7 .5 -5.5 4.5 2 7 -6.5-4 -6.5 4 2-7 -5.5-4.5 7-.5 z" fill="#2A2140"/>
  {% else %}
  <rect x="34" y="82" width="52" height="34" rx="4" fill="#F6F8F3"/>
  <line x1="42" y1="94" x2="78" y2="94" stroke="#1E2B24" stroke-width="2"/>
  <line x1="46" y1="103" x2="74" y2="103" stroke="#5F6C64" stroke-width="1.5"/>
  {% endif %}
  <rect x="30" y="50" width="8" height="80" rx="4" fill="#fff" opacity=".35"/>
</svg>
{% endif %}
{%- endmacro %}
"""

HOME = r"""{% extends "base.html" %}
{% from "art.html" import art %}
{% block style %}
  .hero { display: grid; grid-template-columns: 1.15fr .85fr; gap: 48px;
          align-items: center; padding: 28px 0 64px; }
  .hero .stack > * + * { margin-top: 22px; }
  .hero-art { background: {{ featured.colors[0] }}66; aspect-ratio: 1 / 1.05;
              position: relative; padding: 24px 24px 104px; }
  .hero-art svg { width: 46%; }
  .hero-tag { position: absolute; left: 20px; right: 20px; bottom: 20px;
              display: flex; justify-content: space-between; align-items: center;
              gap: 12px; background: var(--card); border-radius: 12px; padding: 12px 14px; }
  .hero-tag b { font-family: var(--serif); font-size: 18px; }
  .shelf-head { display: flex; justify-content: space-between; align-items: end;
                gap: 16px; border-bottom: 2px solid var(--ink); padding-bottom: 12px;
                margin-bottom: 28px; }
  .grid { display: grid; gap: 34px 24px;
          grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); }
  .item .art { aspect-ratio: 1 / 1; margin-bottom: 14px; }
  .item a.name { color: var(--ink); text-decoration: none; }
  .item a.name:hover { text-decoration: underline; }
  .item .notes { font-size: 14px; margin: 4px 0 12px; }
  .item .row { display: flex; align-items: center; justify-content: space-between; }
  .item .price { font-weight: 700; font-size: 17px; }
  .members { margin-top: 72px; background: var(--plum); color: #EDE7F6;
             border-radius: 22px; display: grid; grid-template-columns: 220px 1fr;
             gap: 36px; align-items: center; padding: 34px 40px; }
  .members .art { background: var(--plum-2); aspect-ratio: 1 / 1; }
  .members h2 { color: #fff; }
  .members p { color: #CFC5E3; max-width: 54ch; margin: 10px 0 20px; }
  .members .btn { background: var(--gold); border-color: var(--gold); }
  @media (max-width: 820px) {
    .hero { grid-template-columns: 1fr; gap: 28px; }
    .members { grid-template-columns: 1fr; padding: 26px; }
    .members .art { max-width: 200px; }
  }
{% endblock %}
{% block body %}
  <section class="hero">
    <div class="stack">
      <h1>Small-batch candles and soaps, poured by hand.</h1>
      <p class="lede">Soy wax, cotton wicks and cold-pressed bars, made a few dozen at a
        time in our Bristol workshop. Light one tonight.</p>
      <p><a class="btn" href="#shelf">Shop the shelf</a></p>
    </div>
    <div class="art hero-art">
      {{ art(featured.kind, featured.colors) }}
      <div class="hero-tag">
        <span><b>{{ featured.name }}</b><br><span class="muted">{{ featured.notes }}</span></span>
        <form method="post" action="/cart/add">
          <input type="hidden" name="product" value="{{ featured_slug }}">
          <input type="hidden" name="next" value="/">
          <button class="btn small" type="submit">Add, {{ featured.price|money }}</button>
        </form>
      </div>
    </div>
  </section>

  <section id="shelf">
    <div class="shelf-head">
      <h2>The shelf</h2>
      <p class="muted">{{ products|length - 1 }} scents in stock</p>
    </div>
    <div class="grid">
      {% for slug, p in products.items() if not p.members_only %}
      <article class="item">
        <a class="art" href="/product/{{ slug }}" style="background: {{ p.colors[0] }}55"
           aria-label="{{ p.name }}">{{ art(p.kind, p.colors) }}</a>
        <h3><a class="name" href="/product/{{ slug }}">{{ p.name }}</a></h3>
        <p class="notes muted">{{ p.notes }}</p>
        <div class="row">
          <span class="price">{{ p.price|money }}</span>
          <form method="post" action="/cart/add">
            <input type="hidden" name="product" value="{{ slug }}">
            <input type="hidden" name="next" value="/#shelf">
            <button class="btn small ghost" type="submit">Add to cart</button>
          </form>
        </div>
      </article>
      {% endfor %}
    </div>
  </section>

  {% set r = products['midnight-reserve'] %}
  <section class="members">
    <div class="art">{{ art(r.kind, r.colors) }}</div>
    <div>
      <h2>{{ r.name }} is this month's members' drop</h2>
      <p>{{ r.notes }}. One numbered batch, poured for premium members only. When it's gone,
         it's gone.</p>
      <a class="btn" href="/premium">See the members' area</a>
    </div>
  </section>
{% endblock %}"""

PRODUCT = r"""{% extends "base.html" %}
{% from "art.html" import art %}
{% block title %}{{ product.name }} | Sally's Shop{% endblock %}
{% block style %}
  .crumbs { font-size: 14px; margin: 10px 0 24px; }
  .detail { display: grid; grid-template-columns: 1fr 1fr; gap: 56px; align-items: start; }
  .detail .art { aspect-ratio: 1 / 1; }
  .detail .stack > * + * { margin-top: 18px; }
  .price { font-size: 26px; font-weight: 700; }
  .facts { border-top: 1px solid var(--line); padding-top: 18px; font-size: 15px; }
  .buy { display: flex; gap: 12px; align-items: end; }
  .buy label { margin-top: 0; }
  .buy select { width: 90px; }
  .locked { background: var(--plum); color: #EDE7F6; border-radius: 14px; padding: 18px 20px; }
  .locked a { color: var(--gold); }
  @media (max-width: 820px) { .detail { grid-template-columns: 1fr; gap: 28px; } }
{% endblock %}
{% block body %}
  <p class="crumbs"><a href="/#shelf">The shelf</a> / {{ product.name }}</p>
  <div class="detail">
    <div class="art" style="background: {{ product.colors[0] }}{{ '' if product.members_only else '55' }}">
      {{ art(product.kind, product.colors) }}
    </div>
    <div class="stack">
      <h1>{{ product.name }}</h1>
      <p class="muted">{{ product.notes }}</p>
      <p class="price">{{ product.price|money }}</p>
      <p class="lede">{{ product.blurb }}</p>
      {% if can_buy %}
      <form class="buy" method="post" action="/cart/add">
        <input type="hidden" name="product" value="{{ slug }}">
        <div>
          <label for="qty">Quantity</label>
          <select id="qty" name="quantity">{% for n in range(1, 6) %}<option>{{ n }}</option>{% endfor %}</select>
        </div>
        <button class="btn" type="submit">Add to cart</button>
      </form>
      {% else %}
      <p class="locked">This one is for premium members only.
        <a href="/premium">Find out about membership</a>.</p>
      {% endif %}
      <p class="facts muted">{{ product.detail }}</p>
    </div>
  </div>
{% endblock %}"""

CART = r"""{% extends "base.html" %}
{% from "art.html" import art %}
{% block title %}Your cart | Sally's Shop{% endblock %}
{% block style %}
  .layout { display: grid; grid-template-columns: 1fr 340px; gap: 40px; align-items: start;
            margin-top: 20px; }
  .line { display: grid; grid-template-columns: 88px 1fr auto; gap: 18px; align-items: center;
          padding: 18px 0; border-bottom: 1px solid var(--line); }
  .line .art { width: 88px; height: 88px; }
  .line .art svg { width: 70%; }
  .line form { display: flex; gap: 10px; align-items: center; margin-top: 8px; }
  .line input { width: 70px; padding: 7px 8px; }
  .line .total { font-weight: 700; }
  .sum p { display: flex; justify-content: space-between; margin-bottom: 10px; }
  .sum .grand { border-top: 1px solid var(--line); padding-top: 14px; font-weight: 700;
                font-size: 18px; }
  .sum .btn { width: 100%; margin-top: 10px; }
  .empty { text-align: center; padding: 60px 20px; }
  .empty .btn { margin-top: 22px; }
  @media (max-width: 820px) { .layout { grid-template-columns: 1fr; } }
{% endblock %}
{% block body %}
  <h1>Your cart</h1>
  {% if lines %}
  <div class="layout">
    <div>
      {% for line in lines %}
      <div class="line">
        <div class="art" style="background: {{ line.product.colors[0] }}55">{{ art(line.product.kind, line.product.colors) }}</div>
        <div>
          <h3>{{ line.product.name }}</h3>
          <p class="muted">{{ line.product.price|money }} each</p>
          <form method="post" action="/cart/update">
            <input type="hidden" name="product" value="{{ line.slug }}">
            <label class="muted" for="q-{{ line.slug }}" style="margin:0;font-weight:400">Qty</label>
            <input id="q-{{ line.slug }}" type="number" name="quantity" min="0" max="10" value="{{ line.qty }}">
            <button class="link-btn" type="submit">Update</button>
            <button class="link-btn" type="submit" name="quantity" value="0">Remove</button>
          </form>
        </div>
        <p class="total">{{ line.total|money }}</p>
      </div>
      {% endfor %}
    </div>
    <aside class="panel sum">
      <p><span>Subtotal</span><span>{{ subtotal|money }}</span></p>
      <p><span>Shipping</span><span>Free</span></p>
      <p class="grand"><span>Total</span><span>{{ subtotal|money }}</span></p>
      <a class="btn" href="/checkout">Check out</a>
      <p class="muted" style="display:block;margin-top:14px;font-size:14px">Members pay with
        store credit from their account.</p>
    </aside>
  </div>
  {% else %}
  <div class="empty">
    <h2>Your cart is empty</h2>
    <p class="muted">Pick a candle or a bar from the shelf.</p>
    <a class="btn" href="/#shelf">Browse the shelf</a>
  </div>
  {% endif %}
{% endblock %}"""

CHECKOUT = r"""{% extends "base.html" %}
{% block title %}Check out | Sally's Shop{% endblock %}
{% block style %}
  .co { max-width: 620px; margin: 20px auto 0; }
  .co .panel { margin-top: 24px; }
  .row { display: flex; justify-content: space-between; gap: 16px; padding: 8px 0; }
  .row.grand { border-top: 1px solid var(--line); margin-top: 8px; padding-top: 14px;
               font-weight: 700; font-size: 18px; }
  .credit { background: #E2B13C22; border: 1.5px solid var(--wax); border-radius: 12px;
            padding: 16px 18px; margin-top: 22px; }
  .co .btn { width: 100%; margin-top: 22px; }
{% endblock %}
{% block body %}
  <div class="co">
    <h1>Check out</h1>
    <div class="panel">
      <h3>Order summary</h3>
      {% for line in lines %}
      <div class="row"><span>{{ line.qty }} &times; {{ line.product.name }}</span><span>{{ line.total|money }}</span></div>
      {% endfor %}
      <div class="row"><span>Shipping</span><span>Free</span></div>
      <div class="row grand"><span>Total</span><span>{{ subtotal|money }}</span></div>

      <div class="credit">
        <div class="row" style="padding:0"><b>Pay with store credit</b><span>{{ user.credit_cents|money }} available</span></div>
        {% if user.credit_cents >= subtotal %}
        <p class="muted">You'll have {{ (user.credit_cents - subtotal)|money }} left after this order.</p>
        {% else %}
        <p class="error-text" style="margin-top:6px">You need {{ (subtotal - user.credit_cents)|money }} more credit. Remove something from your cart to continue.</p>
        {% endif %}
      </div>

      <form method="post">
        <button class="btn" type="submit" {{ 'disabled' if user.credit_cents < subtotal }}>Place order, {{ subtotal|money }}</button>
      </form>
      <p class="muted" style="margin-top:14px;font-size:14px"><a href="/cart">Back to cart</a></p>
    </div>
  </div>
{% endblock %}"""

ORDER = r"""{% extends "base.html" %}
{% block title %}Order {{ order.id }} | Sally's Shop{% endblock %}
{% block style %}
  .done { max-width: 620px; margin: 30px auto 0; }
  .done .stack > * + * { margin-top: 12px; }
  .row { display: flex; justify-content: space-between; padding: 8px 0; }
  .row.grand { border-top: 1px solid var(--line); margin-top: 8px; padding-top: 14px; font-weight: 700; }
  .done .btn { margin-top: 24px; }
{% endblock %}
{% block body %}
  <div class="done">
    <div class="stack">
      <h1>Order {{ order.id }} is confirmed</h1>
      <p class="lede">Thanks, {{ user.username }}. We'll pour and pack it this week.
        Placed {{ order.created_at }} UTC.</p>
    </div>
    <div class="panel" style="margin-top:26px">
      {% for item in items %}
      <div class="row"><span>{{ item.quantity }} &times; {{ item.name }}</span><span>{{ (item.quantity * item.price_cents)|money }}</span></div>
      {% endfor %}
      <div class="row grand"><span>Paid with store credit</span><span>{{ order.total_cents|money }}</span></div>
      <p class="muted" style="margin-top:12px">Credit left on your account: {{ user.credit_cents|money }}</p>
    </div>
    <a class="btn" href="/#shelf">Keep shopping</a>
    <a class="btn ghost" href="/account" style="margin-left:8px">View your orders</a>
  </div>
{% endblock %}"""

LOGIN = r"""{% extends "base.html" %}
{% block title %}Sign in | Sally's Shop{% endblock %}
{% block body %}
  <div class="panel narrow">
    <h1 style="font-size:34px">Sign in</h1>
    <p class="muted" style="margin-top:8px">Members and shop staff.</p>
    <form method="post">
      <label for="username">Username</label>
      <input id="username" name="username" autocomplete="username" autofocus required>
      <label for="password">Password</label>
      <input id="password" name="password" type="password" autocomplete="current-password" required>
      {% if error %}<p class="error-text" role="alert">{{ error }}</p>{% endif %}
      <button class="btn" type="submit" style="width:100%;margin-top:24px">Sign in</button>
    </form>
  </div>
{% endblock %}"""

ACCOUNT = r"""{% extends "base.html" %}
{% block title %}Your account | Sally's Shop{% endblock %}
{% block style %}
  .acct { display: grid; grid-template-columns: 320px 1fr; gap: 32px; align-items: start;
          margin-top: 20px; }
  .acct dl { margin: 18px 0 0; }
  .acct dt { font-size: 14px; color: var(--smoke); margin-top: 14px; }
  .acct dd { margin: 2px 0 0; font-weight: 600; font-size: 18px; }
  .plan-premium { color: var(--plum-2); }
  table { width: 100%; border-collapse: collapse; margin-top: 14px; }
  th, td { text-align: left; padding: 12px 8px; border-bottom: 1px solid var(--line); }
  th { font-size: 14px; color: var(--smoke); font-weight: 600; }
  td:last-child, th:last-child { text-align: right; }
  @media (max-width: 820px) { .acct { grid-template-columns: 1fr; } }
{% endblock %}
{% block body %}
  <h1>Hello, {{ user.username }}</h1>
  <div class="acct">
    <div class="panel">
      <h3>Your account</h3>
      <dl>
        <dt>Plan</dt>
        <dd class="{{ 'plan-premium' if user.is_premium }}">{{ 'Premium' if user.is_premium else 'Free' }}</dd>
        <dt>Store credit</dt>
        <dd>{{ user.credit_cents|money }}</dd>
        <dt>Role</dt>
        <dd>{{ 'Shop staff' if user.role == 'admin' else 'Member' }}</dd>
      </dl>
      <p style="margin-top:22px"><a class="btn small" href="/premium">Members' area</a></p>
    </div>
    <div class="panel">
      <h3>Your orders</h3>
      {% if orders %}
      <table>
        <thead><tr><th>Order</th><th>Placed (UTC)</th><th>Items</th><th>Total</th></tr></thead>
        <tbody>
          {% for o in orders %}
          <tr><td><a href="/orders/{{ o.id }}">#{{ o.id }}</a></td><td>{{ o.created_at }}</td><td>{{ o.items }}</td><td>{{ o.total_cents|money }}</td></tr>
          {% endfor %}
        </tbody>
      </table>
      {% else %}
      <p class="muted" style="margin-top:12px">No orders yet. <a href="/#shelf">Browse the shelf</a>
        and check out with your store credit.</p>
      {% endif %}
    </div>
  </div>
{% endblock %}"""

PREMIUM = r"""{% extends "base.html" %}
{% from "art.html" import art %}
{% block title %}Members | Sally's Shop{% endblock %}
{% block style %}
  body { background: var(--plum); color: #EDE7F6; }
  .strip { background: #1B1529; }
  header .wordmark, header .nav a { color: #F3EEFB; }
  header .wordmark small { color: #B3A7CC; }
  header .nav .cart { background: var(--gold); color: var(--plum); }
  footer { border-color: #4A3D63; }
  footer .bar, footer a { color: #B3A7CC; }
  .flash p { background: var(--plum-2); color: #EDE7F6; }
  .club { display: grid; grid-template-columns: .9fr 1.1fr; gap: 56px; align-items: center;
          padding: 30px 0 20px; }
  .club .art { background: var(--plum-2); aspect-ratio: 1 / 1; }
  .club h1 { color: #fff; }
  .club .lede { color: #CFC5E3; }
  .club .stack > * + * { margin-top: 20px; }
  .token { background: #1B1529; border: 1.5px solid var(--gold); border-radius: 14px;
           padding: 18px 20px; }
  .token code { display: block; margin-top: 8px; color: var(--gold); font-size: 17px;
                word-break: break-all; }
  .note { border-left: 4px solid var(--gold); padding: 6px 0 6px 16px; color: #CFC5E3; }
  .club .btn { background: var(--gold); border-color: var(--gold); color: var(--plum); }
  .club .btn:hover { background: #E8C878; }
  @media (max-width: 820px) { .club { grid-template-columns: 1fr; gap: 28px; } .club .art { max-width: 320px; } }
{% endblock %}
{% block body %}
  <section class="club">
    <div class="art">{{ art(reserve.kind, reserve.colors) }}</div>
    <div class="stack">
      {% if gets_drop %}
        <h1>Welcome to the members' club</h1>
        <p class="lede">Your premium plan is active. Here is this month's drop code, and
          {{ reserve.name }} is open for you to order.</p>
        <div class="token"><span>This month's drop code</span><code>{{ flag }}</code></div>
        <form method="post" action="/cart/add">
          <input type="hidden" name="product" value="midnight-reserve">
          <button class="btn" type="submit">Add {{ reserve.name }} to cart, {{ reserve.price|money }}</button>
        </form>
      {% elif is_premium %}
        <h1>Staff preview</h1>
        <p class="lede">You're signed in with a staff account. You can preview the members'
          area, but staff accounts don't receive member drops.</p>
        <p class="note">Drop codes are issued to member accounts only.</p>
      {% else %}
        <h1>{{ reserve.name }} is for members</h1>
        <p class="lede">{{ reserve.blurb }} {{ reserve.notes }}.</p>
        <p class="note">Your account is on the Free plan. Premium members get the monthly
          drop code and first pick of every numbered batch.</p>
        <p class="muted" style="color:#B3A7CC">Premium memberships are set up by the shop team in store.</p>
      {% endif %}
    </div>
  </section>
{% endblock %}"""

ADMIN = r"""{% extends "base.html" %}
{% block title %}Staff | Sally's Shop{% endblock %}
{% block style %}
  .stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; margin: 24px 0; }
  .stats .panel p { font-family: var(--serif); font-size: 34px; font-weight: 600; margin-top: 4px; }
  .tool { display: flex; justify-content: space-between; align-items: center; gap: 20px; }
  @media (max-width: 720px) { .stats { grid-template-columns: 1fr; } .tool { flex-direction: column; align-items: start; } }
{% endblock %}
{% block body %}
  <h1>Staff tools</h1>
  <p class="lede" style="margin-top:10px">Signed in as {{ user.username }}. Everything here is internal.</p>
  <div class="stats">
    <div class="panel"><span class="muted">Orders</span><p>{{ stats.orders }}</p></div>
    <div class="panel"><span class="muted">Revenue</span><p>{{ stats.revenue|money }}</p></div>
    <div class="panel"><span class="muted">Member accounts</span><p>{{ members }}</p></div>
  </div>
  <div class="panel tool">
    <div>
      <h3>Service diagnostics</h3>
      <p class="muted" style="margin-top:6px">Check that the payment and shipping services resolve from the shop server.</p>
    </div>
    <a class="btn" href="/admin/diagnostics">Open diagnostics</a>
  </div>
{% endblock %}"""

DIAGNOSTICS = r"""{% extends "base.html" %}
{% block title %}Diagnostics | Sally's Shop{% endblock %}
{% block style %}
  .diag { max-width: 760px; }
  .diag form { display: flex; gap: 12px; align-items: end; }
  .diag form div { flex: 1; }
  pre { background: var(--ink); color: #DCE6DA; border-radius: 12px; padding: 18px;
        overflow: auto; font-size: 14px; line-height: 1.5; margin-top: 22px; white-space: pre-wrap; }
{% endblock %}
{% block body %}
  <p style="margin:10px 0 18px"><a href="/admin">Staff tools</a> / Diagnostics</p>
  <div class="panel diag">
    <h1 style="font-size:32px">Service connectivity check</h1>
    <p class="muted" style="margin-top:8px">Looks up a host name from the shop server.</p>
    <form method="post">
      <div>
        <label for="target">Host to check</label>
        <input id="target" name="target" placeholder="payments.example.com" value="{{ target }}" autofocus>
      </div>
      <button class="btn" type="submit">Run check</button>
    </form>
    {% if output is not none %}<pre>{{ output }}</pre>{% endif %}
  </div>
{% endblock %}"""

ERROR = r"""{% extends "base.html" %}
{% block title %}{{ code }} | Sally's Shop{% endblock %}
{% block body %}
  <div class="panel narrow" style="text-align:center">
    <h1>{{ code }}</h1>
    <p class="lede" style="margin:12px auto 22px">{{ message }}</p>
    <a class="btn" href="/">Back to the shop</a>
  </div>
{% endblock %}"""

TEMPLATES = {
    "base.html": BASE,
    "art.html": ART,
    "home.html": HOME,
    "product.html": PRODUCT,
    "cart.html": CART,
    "checkout.html": CHECKOUT,
    "order.html": ORDER,
    "login.html": LOGIN,
    "account.html": ACCOUNT,
    "premium.html": PREMIUM,
    "admin.html": ADMIN,
    "diagnostics.html": DIAGNOSTICS,
    "error.html": ERROR,
}
