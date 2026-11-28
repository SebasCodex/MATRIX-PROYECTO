# Abrir las wikis como bóvedas de Obsidian

Esta guía es para una persona no técnica. No requiere claves ni datos reales.

## Estado

T10 está **lista para captura humana**. El repositorio contiene las wikis sintéticas
de prueba y el script puede comprobar sus enlaces. No se incluye una captura fabricada.

## Instalar Obsidian

1. Descargue la aplicación gratuita desde el sitio oficial de Obsidian.
2. Instale la aplicación y ábrala.
3. No cree una cuenta ni configure sincronización si no es necesaria.

## Abrir wiki-claude

1. Seleccione "Abrir carpeta como bóveda".
2. Elija la carpeta `C:\Users\sebit\Desktop\MATRIX\MATRIX\wiki-claude`.
3. Confirme la apertura.
4. Abra `index.md`.
5. Abra el panel de grafo y elija "Abrir vista de grafo".
6. Tome una captura de pantalla que muestre el grafo y el nombre de la bóveda.

## Abrir wiki-deepseek

Repita el mismo procedimiento con:
`C:\Users\sebit\Desktop\MATRIX\MATRIX\wiki-deepseek`.

## Guardar capturas

Guarde las imágenes reales en `docs/capturas/` con nombres:

- `obsidian-wiki-claude.png`
- `obsidian-wiki-deepseek.png`

No se aceptan imágenes generadas artificialmente ni capturas sin pertenecer a Obsidian.

## Comprobación automatizada

Desde PowerShell, en la raíz del repositorio:

```powershell
python scripts/verificar_obsidian.py
```

El resultado esperado en las wikis sintéticas es `0 enlaces rotos` para cada wiki.
