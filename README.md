# Beton hry — iPhone aplikace

Hra (Solitaire, Mahjong, Mahjong u stolu, Carrom) je celá v `web/index.html`.
Aplikace kolem ní je malý obal ve Swiftu (`App/`), projekt se generuje z `project.yml` (XcodeGen).

Každý push do `main` → GitHub Actions na Macu sestaví aplikaci → nahraje do TestFlightu.
Každé 2 měsíce se build obnoví sám (TestFlight buildy vyprší po 90 dnech).

## Secrets (Settings → Secrets and variables → Actions)
- `ASC_KEY_ID` – Key ID týmového klíče App Store Connect API (role Admin)
- `ASC_ISSUER_ID` – Issuer ID ze stejné stránky
- `ASC_KEY` – celý obsah souboru `AuthKey_XXXX.p8`
- `APPLE_TEAM_ID` – nepovinné, zjistí se samo
