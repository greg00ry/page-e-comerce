
BASE_HTML = '''
<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Panel projektu wielosklepowego</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>📦</text></svg>">
<style>
:root{
    --bg:#f6f7fb; --card:#fff; --text:#1c2430; --muted:#5c6675; 
    --line:#d9dfeb; --primary:#0f5fd7; --ok:#1f8f4e; --warn:#b76e00; --err:#b42318;
    --sidebar-bg: #272d3b; --sidebar-hover: #1e222d; --sidebar-text: #a1a7b3;
}
* {box-sizing:border-box} 
body {margin:0; font-family:Arial,sans-serif; background:var(--bg); color:var(--text); display:flex; height:100vh; overflow:hidden;}

.sidebar { width: 260px; background: var(--sidebar-bg); color: #fff; display: flex; flex-direction: column; overflow-y: auto; flex-shrink: 0; box-shadow: 2px 0 5px rgba(0,0,0,0.1); }
.sidebar-logo { padding: 24px 20px; font-size: 18px; font-weight: bold; border-bottom: 1px solid #363d4d; color: #fff; margin-bottom: 5px; display: flex; align-items: center; gap: 10px;}

.sidebar-header-action {
    padding: 15px 20px 5px 20px;
    width: 100%;
}
.sidebar-footer {
    margin-top: auto; 
    padding: 20px;
    border-top: 1px solid #363d4d;
    width: 100%;
}

.sidebar-divider { 
    border: none; 
    border-top: 1px solid #363d4d; 
    margin: 10px 20px 5px 20px; 
}

.sidebar button.btn-sidebar-import {
    display: block;
    width: 100%;
    background: var(--ok) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 10px; 
    padding: 12px 14px !important;
    font-family: Arial, sans-serif;
    font-weight: bold;
    font-size: 13px;
    text-align: center;
    cursor: pointer;
    box-shadow: 0 4px 12px rgba(31, 143, 78, 0.3) !important; 
    transition: all 0.2s ease;
}
.sidebar button.btn-sidebar-import:hover {
    transform: translateY(-1px); 
    box-shadow: 0 6px 16px rgba(31, 143, 78, 0.45) !important;
    opacity: 0.95;
}

.sidebar button.btn-sidebar-reset {
    display: block;
    width: 100%;
    background: var(--err) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 10px; 
    padding: 12px 14px !important;
    font-family: Arial, sans-serif;
    font-weight: bold;
    font-size: 13px;
    text-align: center;
    cursor: pointer;
    box-shadow: 0 4px 12px rgba(180, 35, 24, 0.3) !important; 
    transition: all 0.2s ease;
}
.sidebar button.btn-sidebar-reset:hover {
    transform: translateY(-1px); 
    box-shadow: 0 6px 16px rgba(180, 35, 24, 0.45) !important;
    opacity: 0.95;
}

.menu-section { padding: 15px 20px 5px; font-size: 11px; text-transform: uppercase; color: #6b7280; font-weight: bold; letter-spacing: 1px; font-family: Arial, sans-serif;}
.menu-item { padding: 10px 20px; display: flex; align-items: center; color: var(--sidebar-text); text-decoration: none; cursor: pointer; transition: 0.2s; font-size: 14px; font-weight: bold; font-family: Arial, sans-serif;}
.menu-item:hover { background: var(--sidebar-hover); color: #fff; border-left: 3px solid var(--primary); padding-left: 17px; }

.submenu-item { 
    padding: 8px 20px 8px 40px; 
    display: block; 
    color: var(--sidebar-text) !important; 
    text-decoration: none; 
    font-size: 13px !important; 
    font-weight: normal !important;
    font-family: Arial, sans-serif !important;
    cursor: pointer; 
    transition: 0.2s;
    background: none !important;
    border: none !important;
    text-align: left !important;
    width: 100%;
}
.submenu-item:hover { color: #fff !important; }

.sidebar form { margin: 0; }
.sidebar button:not(.btn-sidebar-reset):not(.btn-sidebar-import) { background: none; border: none; color: inherit; font: inherit; text-align: left; width: 100%; cursor: pointer; }

/* Main Layout */

.main-wrapper { flex: 1; display: flex; flex-direction: column; overflow: hidden; background: var(--bg); }
.top-bar {background:#fff; padding:12px 24px; border-bottom:1px solid var(--line); display:flex; justify-content:flex-end; align-items:center; gap:16px; flex-shrink: 0;}

.btn-logout {
    display: inline-block;
    background: #fee2e2;
    color: #991b1b;
    text-decoration: none;
    border: none;
    border-radius: 10px;
    padding: 6px 12px;
    font-size: 14px;
    font-weight: bold;
    cursor: pointer;
    transition: all 0.2s ease;
}
.btn-logout:hover {
    background: #fca5a5;
    color: #7f1d1d;
    transform: translateY(-1px);
    box-shadow: 0 4px 8px rgba(153, 27, 27, 0.2);
}

.main-content { flex: 1; overflow-y: auto; padding: 24px; }
.container { max-width:1180px; margin:0 auto; }


.panel-section { display: none; }

/* Cards & Components */
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;box-shadow:0 1px 4px rgba(0,0,0,.04); margin-bottom: 24px;}
h1,h2,h3{margin:0 0 12px} p{color:var(--muted)} .actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:10px;}
button,a.btn{display:inline-block;background:var(--primary);color:#fff;text-decoration:none;border:none;border-radius:10px;padding:10px 14px;cursor:pointer;font-weight:bold; transition: 0.2s;}
button:hover,a.btn:hover{opacity: 0.9;}
a.btn.secondary,button.secondary{background:#eef3ff;color:#173a7a} 
.status{padding:10px 12px;border-radius:10px;margin:12px 0}
.ok{background:#eaf7ef;color:var(--ok)} .warn{background:#fff6e5;color:var(--warn)} .err{background:#fdecec;color:var(--err)}
table{width:100%;border-collapse:collapse;background:#fff} th,td{padding:10px;border-bottom:1px solid var(--line);text-align:left;font-size:14px}
.badge{display:inline-block;padding:4px 8px;border-radius:999px;background:#eef3ff;color:#173a7a;font-size:12px}
code{background:#eef2f7;padding:2px 6px;border-radius:6px}.muted{color:var(--muted)}
a.order-link{color:#0f5fd7;text-decoration:none;font-weight:700} a.order-link:hover{text-decoration:underline}
input, select {width:100%; padding:8px; margin:6px 0 12px; border:1px solid var(--line); border-radius:6px;}
label {font-size:13px; font-weight:bold; color:var(--text)}
.store-item {display:flex; justify-content:space-between; align-items:center; padding:10px 0; border-bottom:1px solid var(--line);}
.store-item:last-child {border-bottom:none;}
.store-actions {display:flex; gap:6px;}

/* Asystent AI (iframe z mikroserwisu ecommerce-agent) */
.agent-toggle {position:fixed; right:20px; bottom:20px; z-index:1000; width:56px; height:56px; border:0; border-radius:50%; background:var(--primary); color:#fff; font-size:24px; cursor:pointer; box-shadow:0 4px 14px rgba(15,95,215,.35);}
.agent-toggle:hover {background:#0b4fb5;}
.agent-panel {position:fixed; right:20px; bottom:88px; z-index:1000; width:min(400px, calc(100vw - 32px)); height:min(620px, calc(100vh - 110px)); background:var(--card); border:1px solid var(--line); border-radius:12px; overflow:hidden; box-shadow:0 10px 30px rgba(28,36,48,.18);}
.agent-panel[hidden] {display:none;}
.agent-panel iframe {width:100%; height:100%; border:0; display:block;}
@media (max-width:480px) { .agent-toggle {right:16px; bottom:16px;} .agent-panel {right:16px; bottom:84px;} }
</style>
</head>
<body>

<div class="sidebar">
    <div class="sidebar-logo">📦 MyStore Hub</div>

    <div class="sidebar-header-action">
        <form method="post" action="{{ url_for('import_orders') }}">
            <button type="submit" class="btn-sidebar-import">Pobierz zamówienia</button>
        </form>
    </div>

    <div class="menu-section">Główne</div>
    <a href="#zamowienia" class="menu-item">Zamówienia</a>
    <a href="#zamowienia" class="submenu-item">Lista zamówień</a>

    <hr class="sidebar-divider">

    <div class="menu-section">Sklepy</div>
    <a href="#sklepy" class="menu-item">Sklepy</a>
    <a href="#dodaj-sklep" class="submenu-item">Dodaj Sklep</a>
    <a href="#sklepy" class="submenu-item">Status połączeń API</a>

    <hr class="sidebar-divider">

    <div class="menu-section">System</div>
    <a href="#ustawienia" class="menu-item">Ustawienia</a>
    <a href="#uzytkownik" class="submenu-item">Użytkownik</a>
    
    <div class="menu-item">Baza danych</div>
    <form method="post" action="{{ url_for('create_database') }}">
        <button type="submit" class="submenu-item">Inicjowanie bazy danych</button>
    </form>

    <div class="sidebar-footer">
        <form method="post" action="{{ url_for('drop_database') }}" onsubmit="return confirm('CZY NA PEWNO? Usunie to wszystkie dane z bazy!');">
            <button type="submit" class="btn-sidebar-reset">Reset bazy / Status</button>
        </form>
    </div>
</div>

<div class="main-wrapper">
    <div class="top-bar">
        <span>Zalogowano jako: <strong>{{ current_user.username }}</strong></span>
        <a href="{{ url_for('logout') }}" class="btn-logout">Wyloguj się</a>
    </div>

    <div class="main-content">
        <div class="container">
            <h1>Dashboard Manager</h1>
            {% if message %}<div class="status {{ category }}">{{ message }}</div>{% endif %}

            <div class="grid panel-section" id="sklepy">
              <div class="card" id="dodaj-sklep">
                <h2>Dodaj nowy sklep WooCommerce</h2>
                <form method="post" action="{{ url_for('add_store') }}">
                    <label>Nazwa własna sklepu</label>
                    <input type="text" name="store_name" placeholder="np. Mój Sklep" required>
                    <label>Adres URL sklepu (z https://)</label>
                    <input type="url" name="store_url" placeholder="https://mojsklep.pl" required>
                    <label>Consumer Key (ck_...)</label>
                    <input type="text" name="consumer_key" required>
                    <label>Consumer Secret (cs_...)</label>
                    <input type="text" name="consumer_secret" required>
                    <button type="submit" style="width:100%">Zapisz i dodaj sklep</button>
                </form>
              </div>

              <div class="card">
                <h2>Podpięte sklepy (API)</h2>
                {% if stores %}
                    <div style="margin-bottom:15px;">
                    {% for s in stores %}
                        <div class="store-item">
                            <div>
                                <strong>{{ s.store_name }}</strong><br>
                                <small class="muted">{{ s.store_url }}</small>
                            </div>
                            <div class="store-actions">
                                <form method="post" action="{{ url_for('test_store', store_id=s.id) }}" style="margin:0;">
                                    <button type="submit" class="btn secondary" style="padding:4px 8px; font-size:12px;">Testuj</button>
                                </form>
                                <form method="post" action="{{ url_for('delete_store', store_id=s.id) }}" onsubmit="return confirm('Usuwamy ten sklep?');" style="margin:0;">
                                    <button type="submit" style="background:var(--err); padding:4px 8px; font-size:12px;">Usuń</button>
                                </form>
                            </div>
                        </div>
                    {% endfor %}
                    </div>
                {% else %}
                    <p class="warn" style="padding:10px; border-radius:8px;">Nie masz jeszcze dodanego żadnego sklepu.</p>
                {% endif %}
              </div>
            </div>

            <div class="card panel-section" id="zamowienia">
              <h2>Zagregowany raport zamówień</h2>
              <p>Rekordy: <span class="badge">{{ stats.orders_count }}</span> | Pozycje: <span class="badge">{{ stats.items_count }}</span> | Obrót: <span class="badge">{{ stats.total_sum }}</span></p>
              <table>
                <thead><tr><th>Sklep</th><th>ID</th><th>Data</th><th>Klient</th><th>Status</th><th>Kwota</th><th>Płatność</th></tr></thead>
                <tbody>
                  {% for o in orders %}
                  <tr>
                    <td><span class="badge" style="background:#e1ebfa;">{{ o.store_name }}</span></td>
                    <td><a class="order-link" href="{{ url_for('order_detail', order_id=o.id, store_id=o.store_id) }}">#{{ o.id }}</a></td>
                    <td>{{ o.date_created or '' }}</td>
                    <td>{{ (o.billing_first_name or '') ~ ' ' ~ (o.billing_last_name or '') }}</td>
                    <td>{{ o.status }}</td>
                    <td>{{ o.total }} {{ o.currency }}</td>
                    <td>{{ o.payment_method_title or '' }}</td>
                  </tr>
                  {% else %}
                  <tr><td colspan="7" class="muted" style="text-align:center; padding:30px;">Brak danych. Użyj opcji "Pobierz zamówienia" w menu.</td></tr>
                  {% endfor %}
                </tbody>
              </table>
            </div>

            <div class="card panel-section" id="uzytkownik" style="max-width:500px;">
              <h2>Ustawienia Użytkownika</h2>
              <form method="post" action="{{ url_for('change_password') }}">
                  <label>Obecne hasło</label>
                  <input type="password" name="current_password" required>
                  <label>Nowe hasło</label>
                  <input type="password" name="new_password" required>
                  <button type="submit" class="btn secondary">Zaktualizuj hasło</button>
              </form>
            </div>

        </div>
    </div>
</div>

<script>
document.addEventListener("DOMContentLoaded", () => {
    const sections = document.querySelectorAll('.panel-section');
    const triggers = document.querySelectorAll('.sidebar a[href^="#"]');

    function switchTab(hash) {
        let targetId = hash;
        if (hash === '#dodaj-sklep') targetId = '#sklepy';
        if (hash === '#ustawienia') targetId = '#uzytkownik';
        
        const target = document.querySelector(targetId);
        if (!target) return;

        sections.forEach(sec => sec.style.display = 'none');
        
        if(target.id === 'sklepy') {
            target.style.display = 'grid';
        } else {
            target.style.display = 'block';
        }
    }

    triggers.forEach(link => {
        link.addEventListener('click', (e) => {
            const hash = link.getAttribute('href');
            if(hash === '#') return;
            
            e.preventDefault();
            history.pushState(null, null, hash);
            switchTab(hash);
        });
    });

    const initialHash = window.location.hash || '#zamowienia';
    switchTab(initialHash);
});
</script>

<!-- Asystent AI: strona czatu serwowana przez mikroserwis ecommerce-agent na tym samym hoście -->
<button type="button" id="agent-toggle" class="agent-toggle" title="Asystent sklepu" aria-label="Otwórz asystenta" aria-expanded="false">💬</button>
<div id="agent-panel" class="agent-panel" hidden>
    <iframe id="agent-frame" title="Asystent sklepu"></iframe>
</div>
<script>
(function () {
    var AGENT_PORT = 8085;
    var btn = document.getElementById('agent-toggle');
    var panel = document.getElementById('agent-panel');
    var frame = document.getElementById('agent-frame');
    btn.addEventListener('click', function () {
        // iframe ładujemy dopiero przy pierwszym otwarciu
        if (!frame.getAttribute('src')) {
            frame.src = location.protocol + '//' + location.hostname + ':' + AGENT_PORT + '/widget';
        }
        panel.hidden = !panel.hidden;
        btn.textContent = panel.hidden ? '💬' : '✕';
        btn.setAttribute('aria-expanded', String(!panel.hidden));
        btn.setAttribute('aria-label', panel.hidden ? 'Otwórz asystenta' : 'Zamknij asystenta');
    });
})();
</script>

</body>
</html>
'''

DETAIL_HTML = '''
<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Szczegóły zamówienia {{ order.id }}</title>
<style>
:root{--bg:#f6f7fb;--card:#fff;--text:#1c2430;--muted:#5c6675;--line:#d9dfeb;--primary:#0f5fd7}
*{box-sizing:border-box} body{margin:0;font-family:Arial,sans-serif;background:var(--bg);color:var(--text)}
.container{max-width:1180px;margin:0 auto;padding:24px}.grid{display:grid;grid-template-columns:1.2fr .8fr;gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;box-shadow:0 1px 4px rgba(0,0,0,.04)}
table{width:100%;border-collapse:collapse;background:#fff} th,td{padding:10px;border-bottom:1px solid var(--line);text-align:left;font-size:14px}
a.back{display:inline-block;margin-bottom:16px;color:var(--primary);text-decoration:none;font-weight:700} a.back:hover{text-decoration:underline}
.badge{display:inline-block;padding:4px 8px;border-radius:999px;background:#eef3ff;color:#173a7a;font-size:12px}
.muted{color:var(--muted)} @media (max-width: 900px){.grid{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="container">
  <a class="back" href="{{ url_for('index') }}">← Powrót do panelu</a>
  <div class="grid">
    <div class="card">
      <h1>Zamówienie #{{ order.id }}</h1>
      <p><strong>Pochodzenie:</strong> <span class="badge">{{ order.store_name }}</span> ({{ order.store_url }})</p>
      <p><strong>Status:</strong> {{ order.status }}</p>
      <p><strong>Data:</strong> {{ order.date_created or '' }}</p>
      <p><strong>Kwota:</strong> {{ order.total }} {{ order.currency }}</p>
      <p><strong>Metoda płatności:</strong> {{ order.payment_method_title or '' }}</p>
      <h2>Zamówione produkty</h2>
      <table>
        <thead><tr><th>Nazwa</th><th>SKU</th><th>Ilość</th><th>Cena</th><th>Suma</th></tr></thead>
        <tbody>
          {% for it in items %}
          <tr>
            <td>{{ it.name }}</td>
            <td>{{ it.sku or '' }}</td>
            <td>{{ it.quantity }}</td>
            <td>{{ it.price }}</td>
            <td>{{ it.total }}</td>
          </tr>
          {% else %}
          <tr><td colspan="5" class="muted">Brak pozycji w tym zamówieniu.</td></tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
    <div class="card">
      <h2>Dane wysyłkowe i bilingowe</h2>
      <p><strong>{{ order.billing_first_name or '' }} {{ order.billing_last_name or '' }}</strong></p>
      <p>{{ order.billing_address_1 or '' }} {{ order.billing_address_2 or '' }}</p>
      <p>{{ order.billing_postcode or '' }} {{ order.billing_city or '' }}</p>
      <p>{{ order.billing_country or '' }}</p>
      <p><strong>Email:</strong> {{ order.billing_email or '' }}</p>
      <p><strong>Telefon:</strong> {{ order.billing_phone or '' }}</p>
    </div>
  </div>
</div>
</body>
</html>
'''

AUTH_HTML = '''
<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }}</title>
<style>
:root{--bg:#f6f7fb;--card:#fff;--text:#1c2430;--muted:#5c6675;--line:#d9dfeb;--primary:#0f5fd7;--err:#b42318;--ok:#1f8f4e}
*{box-sizing:border-box} body{margin:0;font-family:Arial,sans-serif;background:var(--bg);color:var(--text);display:flex;align-items:center;justify-content:center;height:100vh;}
.auth-box{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:32px;box-shadow:0 4px 12px rgba(0,0,0,.05);width:100%;max-width:400px;}
h1{margin:0 0 20px;text-align:center;}
input{width:100%;padding:12px;margin:8px 0 20px;border:1px solid var(--line);border-radius:8px;font-size:16px;}
button{width:100%;background:var(--primary);color:#fff;border:none;padding:12px;border-radius:10px;cursor:pointer;font-weight:bold;font-size:16px;}
button:hover{opacity:0.9;}
.status{padding:10px;border-radius:8px;margin-bottom:15px;text-align:center;font-size:14px;}
.err{background:#fdecec;color:var(--err)} .ok{background:#eaf7ef;color:var(--ok)}
.links{text-align:center;margin-top:20px;font-size:14px;}
a{color:var(--primary);text-decoration:none;font-weight:bold;} a:hover{text-decoration:underline;}
</style>
</head>
<body>
    <div class="auth-box">
        <h1>{{ title }}</h1>
        {% if msg %}
            <div class="status {% if 'utworzone' in msg or 'czyszczenie' in msg or 'Konto' in msg %}ok{% else %}err{% endif %}">{{ msg }}</div>
        {% endif %}
        <form method="post">
            <label>Nazwa użytkownika</label>
            <input type="text" name="username" required>
            <label>Hasło</label>
            <input type="password" name="password" required>
            <button type="submit">{{ title }}</button>
        </form>
        <div class="links">
            {% if title == "Logowanie" %}
                Nie masz konta? <a href="{{ url_for('register') }}">Zarejestruj się</a>
            {% else %}
                Masz już konto? <a href="{{ url_for('login') }}">Zaloguj się</a>
            {% endif %}
        </div>
    </div>
</body>
</html>
'''