"""
Constructor.io Behavioral Events Monitor
Monitorea beacons de eventos desde 3 ecommerces chilenos
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, List, Set
from dataclasses import dataclass, asdict
from pathlib import Path

from playwright.async_api import async_playwright, Page, Browser, BrowserContext


@dataclass
class BeaconEvent:
    """Estructura para almacenar eventos capturados"""
    timestamp: str
    event_type: str
    url: str
    payload: dict
    status: str = "captured"


class ConstructorBeaconMonitor:
    """Monitor automático de behavioral events del SDK de Constructor.io"""
    
    # Eventos a detectar (extraídos de la URL del beacon)
    EXPECTED_EVENTS = {
        "search_result_load",
        "search_result_click",
        "search_submit",
        "autocomplete_select",
        "input_focus",
        "browse_result_load",
        "browse_result_click",
        "item_detail_load",
        "conversion",
        "purchase",
        "recommendation_result_click",
        "recommendation_result_view"
    }
    
    SITES = {
        "jumbo": {
            "url": "https://jumbo.cl",
            "search_page": "https://jumbo.cl/search?q=test",
            "cookie_selector": "#onetrust-accept-btn-handler"
        },
        "easy": {
            "url": "https://easy.cl",
            "search_page": "https://easy.cl/search?q=test",
            "cookie_selector": "#onetrust-accept-btn-handler"
        },
        "paris": {
            "url": "https://paris.cl",
            "search_page": "https://paris.cl/search?q=test",
            "cookie_selector": "#onetrust-accept-btn-handler"
        }
    }
    
    def __init__(self):
        self.captured_beacons: Dict[str, List[BeaconEvent]] = {
            site: [] for site in self.SITES.keys()
        }
        self.browser: Browser = None
        self.context: BrowserContext = None
        self.page: Page = None
    
    async def setup_beacon_interception(self, page: Page):
        """
        Configura la interceptación de beacons usando:
        1. page.route para capturar requests HTTP
        2. Inyección de JavaScript para monitorear sendBeacon nativo
        """
        
        # Inyecta un interceptor de sendBeacon a nivel de JavaScript
        # Esto se ejecuta en el contexto de la página y captura TODOS los sendBeacon
        beacon_interceptor_js = """
        (function() {
            // Almacenamos la función original de sendBeacon
            const originalSendBeacon = navigator.sendBeacon;
            
            // Reemplazamos con nuestra versión que intercepta
            navigator.sendBeacon = function(url, data) {
                // Disparamos un evento personalizado que podemos capturar desde Playwright
                const event = new CustomEvent('beacon-sent', {
                    detail: {
                        url: url,
                        data: data,
                        timestamp: new Date().toISOString()
                    }
                });
                window.dispatchEvent(event);
                
                // Llamamos a la función original para mantener el funcionamiento normal
                return originalSendBeacon.call(navigator, url, data);
            };
            
            // Exponemos un acceso directo para Playwright
            window.__capturedBeacons = [];
            window.addEventListener('beacon-sent', function(e) {
                window.__capturedBeacons.push({
                    url: e.detail.url,
                    data: e.detail.data,
                    timestamp: e.detail.timestamp
                });
            });
        })();
        """
        
        # Inyecta el script en cada página
        await page.add_init_script(beacon_interceptor_js)
        
        # Configura page.route para capturar requests HTTP a cnstrc.com
        async def handle_route(route):
            request = route.request
            
            # Si es una request a cnstrc.com, la interceptamos
            if "cnstrc.com" in request.url:
                # Intentamos continuar para no bloquear el sitio
                try:
                    await route.abort()  # Abortamos para evitar bloqueos
                except:
                    try:
                        await route.continue_()
                    except:
                        pass
            else:
                await route.continue_()
        
        # Aplicamos el route a todos los requests
        await page.route("**/*", handle_route)
        
        # Configuramos listener para requests capturados
        async def on_request(request):
            if "cnstrc.com" in request.url and "behavioral_action" in request.url:
                try:
                    # Intentamos obtener el POST data
                    post_data = request.post_data
                    if post_data:
                        event_data = self._parse_beacon_url(request.url)
                        self.captured_beacons[self.current_site].append(
                            BeaconEvent(
                                timestamp=datetime.now().isoformat(),
                                event_type=event_data.get("event_type", "unknown"),
                                url=request.url,
                                payload=post_data if isinstance(post_data, dict) else {"raw": post_data}
                            )
                        )
                except Exception as e:
                    print(f"Error procesando request: {e}")
        
        page.on("request", on_request)
    
    async def get_captured_beacons_from_page(self) -> List[Dict]:
        """Extrae los beacons capturados por JavaScript del lado del cliente"""
        try:
            beacons = await self.page.evaluate("window.__capturedBeacons || []")
            return beacons
        except Exception as e:
            print(f"Error obteniendo beacons de la página: {e}")
            return []
    
    def _parse_beacon_url(self, url: str) -> Dict:
        """
        Extrae el tipo de evento de la URL del beacon
        Ej: .../v2/behavioral_action/search_result_load -> search_result_load
        """
        for event_type in self.EXPECTED_EVENTS:
            if event_type in url:
                return {"event_type": event_type}
        return {"event_type": "unknown"}
    
    async def accept_cookies(self):
        """Acepta cookies automáticamente"""
        try:
            cookie_button_selector = self.SITES[self.current_site]["cookie_selector"]
            await self.page.wait_for_selector(cookie_button_selector, timeout=5000)
            await self.page.click(cookie_button_selector)
            await asyncio.sleep(1)  # Espera a que se procesen las cookies
            print(f"✓ Cookies aceptadas en {self.current_site}")
        except Exception as e:
            print(f"⚠ No se pudieron aceptar cookies en {self.current_site}: {e}")
    
    async def monitor_site(self, site_key: str, browser: Browser):
        """Monitorea un sitio específico"""
        self.current_site = site_key
        site_config = self.SITES[site_key]
        
        print(f"\n{'='*60}")
        print(f"Monitoreando: {site_key.upper()} ({site_config['url']})")
        print(f"{'='*60}")
        
        # Crea un contexto de browser
        self.context = await browser.new_context()
        self.page = await self.context.new_page()
        
        # Configura la interceptación de beacons
        await self.setup_beacon_interception(self.page)
        
        try:
            # 1. Navega a la página principal
            print(f"[1/5] Navegando a {site_config['url']}...")
            await self.page.goto(site_config["url"], wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)
            
            # 2. Acepta cookies
            print(f"[2/5] Aceptando cookies...")
            await self.accept_cookies()
            
            # 3. Navega a la página de búsqueda
            print(f"[3/5] Navegando a página de búsqueda...")
            await self.page.goto(site_config["search_page"], wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)
            
            # 4. Interactúa con la página para generar eventos
            print(f"[4/5] Generando eventos de búsqueda...")
            await self._generate_events()
            
            # 5. Captura beacons
            print(f"[5/5] Capturando beacons...")
            beacons = await self.get_captured_beacons_from_page()
            
            # Procesa los beacons capturados
            for beacon in beacons:
                event_data = self._parse_beacon_url(beacon.get("url", ""))
                self.captured_beacons[site_key].append(
                    BeaconEvent(
                        timestamp=beacon.get("timestamp", datetime.now().isoformat()),
                        event_type=event_data.get("event_type", "unknown"),
                        url=beacon.get("url", ""),
                        payload={"data": beacon.get("data", {})}
                    )
                )
            
            print(f"✓ {len(self.captured_beacons[site_key])} eventos capturados en {site_key}")
            
        except Exception as e:
            print(f"✗ Error monitoreando {site_key}: {e}")
        
        finally:
            await self.context.close()
    
    async def _generate_events(self):
        """Genera eventos de usuario para disparar beacons"""
        try:
            # Simula clicks en resultados de búsqueda
            product_links = await self.page.query_selector_all("a[class*='product']")
            if product_links:
                await product_links[0].click()
                await asyncio.sleep(1)
        except:
            pass
        
        try:
            # Simula focus en inputs
            search_inputs = await self.page.query_selector_all("input[type='search'], input[type='text']")
            if search_inputs:
                await search_inputs[0].focus()
                await search_inputs[0].type("laptop")
                await asyncio.sleep(1)
        except:
            pass
    
    async def run(self):
        """Ejecuta el monitor para todos los sitios"""
        print("\n🚀 Constructor.io Behavioral Events Monitor")
        print(f"Fecha/Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        async with async_playwright() as p:
            # Inicia browser (headless=False para ver lo que sucede)
            self.browser = await p.chromium.launch(headless=False)
            
            # Monitorea cada sitio
            for site_key in self.SITES.keys():
                await self.monitor_site(site_key, self.browser)
                await asyncio.sleep(2)  # Pausa entre sitios
            
            await self.browser.close()
        
        # Genera el reporte
        await self.generate_html_report()
    
    async def generate_html_report(self):
        """Genera un reporte HTML con los eventos capturados"""
        html_content = """
        <!DOCTYPE html>
        <html lang="es">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Constructor.io - Reporte de Eventos</title>
            <style>
                * { margin: 0; padding: 0; box-sizing: border-box; }
                body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; padding: 20px; }
                .container { max-width: 1200px; margin: 0 auto; }
                header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 8px; margin-bottom: 30px; }
                header h1 { font-size: 2em; margin-bottom: 10px; }
                header p { opacity: 0.9; }
                .site-section { background: white; border-radius: 8px; margin-bottom: 20px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
                .site-header { background: #f8f9fa; padding: 20px; border-left: 4px solid #667eea; }
                .site-header h2 { margin-bottom: 5px; }
                .event-list { padding: 20px; }
                .event-item { background: #f8f9fa; padding: 15px; margin-bottom: 10px; border-radius: 4px; border-left: 3px solid #667eea; }
                .event-item.success { border-left-color: #10b981; }
                .event-item.warning { border-left-color: #f59e0b; }
                .event-item.error { border-left-color: #ef4444; }
                .event-type { font-weight: bold; color: #667eea; margin-bottom: 5px; }
                .event-time { font-size: 0.85em; color: #666; }
                .summary { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 30px; }
                .summary-card { background: white; padding: 20px; border-radius: 8px; text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
                .summary-card h3 { font-size: 2em; color: #667eea; margin-bottom: 5px; }
                .summary-card p { color: #666; }
                .no-events { text-align: center; padding: 30px; color: #999; }
                .status-badge { display: inline-block; padding: 4px 8px; border-radius: 4px; font-size: 0.8em; margin-left: 10px; }
                .status-badge.captured { background: #10b981; color: white; }
                .status-badge.pending { background: #f59e0b; color: white; }
                footer { text-align: center; padding: 20px; color: #999; font-size: 0.9em; }
            </style>
        </head>
        <body>
            <div class="container">
                <header>
                    <h1>🔍 Constructor.io Behavioral Events Monitor</h1>
                    <p>Reporte de eventos capturados • """ + datetime.now().strftime('%d/%m/%Y %H:%M:%S') + """</p>
                </header>
                
                <div class="summary">
        """
        
        # Resumen general
        total_events = sum(len(events) for events in self.captured_beacons.values())
        for site_key, events in self.captured_beacons.items():
            html_content += f"""
                    <div class="summary-card">
                        <h3>{len(events)}</h3>
                        <p>Eventos en {site_key.upper()}</p>
                    </div>
            """
        
        html_content += f"""
                    <div class="summary-card">
                        <h3>{total_events}</h3>
                        <p>Total de eventos</p>
                    </div>
                </div>
        """
        
        # Detalle por sitio
        for site_key, events in self.captured_beacons.items():
            html_content += f"""
                <div class="site-section">
                    <div class="site-header">
                        <h2>{site_key.upper()}</h2>
                        <p>{len(events)} eventos capturados</p>
                    </div>
                    <div class="event-list">
            """
            
            if not events:
                html_content += """
                        <div class="no-events">
                            <p>❌ No se detectaron eventos en este sitio</p>
                        </div>
                """
            else:
                for event in events:
                    html_content += f"""
                        <div class="event-item success">
                            <div class="event-type">
                                {event.event_type}
                                <span class="status-badge captured">✓ Capturado</span>
                            </div>
                            <div class="event-time">{event.timestamp}</div>
                            <small style="color: #666;">URL: {event.url[:100]}...</small>
                        </div>
                    """
            
            html_content += """
                    </div>
                </div>
            """
        
        html_content += """
                <footer>
                    <p>Generated by Constructor.io Beacon Monitor • Python + Playwright</p>
                </footer>
            </div>
        </body>
        </html>
        """
        
        # Guarda el reporte
        report_path = Path("beacon_monitor_report.html")
        report_path.write_text(html_content, encoding="utf-8")
        print(f"\n✓ Reporte guardado en: {report_path.absolute()}")


async def main():
    monitor = ConstructorBeaconMonitor()
    await monitor.run()


if __name__ == "__main__":
    asyncio.run(main())
