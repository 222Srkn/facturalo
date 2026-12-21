# Factúralo · generador de facturas por país

Web estática de herramientas gratuitas: facturas con los impuestos de cada país hispanohablante.

- `data/paises.json`: los datos fiscales de cada país, con fuentes y fecha de revisión.
- `build.py`: genera la web en `dist/` (páginas, sitemap y robots).
- `assets/`: estilos y la calculadora, compartidos por todas las páginas.
- `fabrica/`: la fábrica (cola de trabajo, control de calidad, propuestas a partir de Search Console e instrucciones).
- `.github/workflows/publicar.yml`: en cada push construye, revisa y publica en GitHub Pages, y avisa a los buscadores.

## Uso

```bash
python3 build.py            # construye dist/
python3 fabrica/validar.py  # control de calidad
```

## Poner tu dominio

1. Cambia `base_url` en `config.json` por tu dominio (por ejemplo `https://facturalo.app`).
2. Genera una clave de IndexNow (32 letras y números) y ponla en `indexnow_key`.
3. Cuando AdSense apruebe la web, pon tu `ca-pub-...` en `adsense_client`.
