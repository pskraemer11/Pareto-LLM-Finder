> **Historisch – Stand 03.11.2026.** Dies ist die Anleitung für die getrennte lokale LM-Studio-Inventur und dient als Herkunftsnachweis. Korrekturen (17.12.2026): Die Inventur wird im Projekt über `automation/list-models.ps1` ausgeführt (Ausgaben in den mit `-ModelsRoot` gewählten Ordner, Standard `D:\LLM-Modelle\Llama-GGUF`); `automation/refresh_workbook.py` liest diese Dateien nicht und lässt den lokalen Bereich `not updated`. Artificial Analysis veröffentlicht keinen Coding- und keinen Agentic-Index mehr; der Free-Endpunkt liefert nur den Intelligence Index, die Coding-/Agentic-Felder sind `null`. Der Skill heißt im Arbeitsbereich `local-llm-runner`. Ein Pfad unter `Documents` ist durch einen `$HOME`-Platzhalter ersetzt.

<!-- Pfadkorrektur 03.11.2026: Die unten genannten Pfade `D:\LLM-Modelle\models\...` existieren nicht. Die Inventurdateien liegen unter `D:\LLM-Modelle\Llama-GGUF\model-list.json` und `D:\LLM-Modelle\Llama-GGUF\gguf-liste.txt`. Das Dokument bleibt ansonsten unveraendert. -->
## Skill: LLM-Benchmark von LM-Studio Modellen
Ziel: Eine präzise Übersicht meiner generativen Modelle, inklusive deren Benchmark-Leistungsdaten unter Berücksichtigung der Basismodell-Referenz.

@hf-cli Aufgabe: Erstellung einer Benchmark-Tabelle für in LM Studio vorhandene LLM-Modelle 

0. Beachte den Skill local-llm-runners

1. Scan & Filter: Verwende den Pfad `D:\LLM-Modelle\models`, um die installierten Modelle zu identifizieren. Diese sind auch in den beiden Dateien gelistet:
`D:\LLM-Modelle\models\model-list_{$DATUM}.json` und `D:\LLM-Modelle\models\gguf-liste_{$DATUM}.txt`.

2. Filterung/black list: Schließe alle Modelle aus, die als als OCR- und Embedding-Modelle oder als Hilfsmodelle für Bildverarbeitungsebene mmproj*.gguf 
 oder als MTP-, DSpark, DFlash(2)-Drafter klassifiziert werden (identifiziere dies über Dateinamen oder Tags wie ocr oder embedding). 
 Erstelle nur eine positive Liste für generative Text-/Chat-/Coding- und Agentic-Modelle.
 
3. **Identifikation**: Jedes Modell in LM Studio ist nur eindeutig durch die **Triple-ID** von Publisher/Modellname@Quantisierung. Zu einem Modell können verschiedene Quantisierungen vorliegen 
als auch diese von verschiedenen Publishern stammen. Die Benchmark-Daten liegen meist für das zugrunde liegenden Basismodell vor, aus dem die Quantisierungen durch den ursprünglichen Hersteller oder andere Provider (mradermacher, bartowski, unsloth etc.) abgeleitet sind. Für manche Modellbasisnamen gibt es noch angehängte Appendix wie -Pro, -Plus, -Max, -Flash: diese werden mit zum Basisnamen gerechnet, weil sie unterschiedliche Modelle und Qualitäten kennzeichnen.
Das Basismodell muss dafür aus den LM Studio Bezeichnungen und Dateipaden abgeleitet werden. 

Die Modellnamen aus den Benchmarks unterscheiden dagegen noch den Reasoning-Aufwand (low, medium, high, xhigh, max), verwende hier für den Vergleich die medium oder high-Varianten.

4. Datenabruf & Base-Model-Logik: Nutze die MCP-Tools @hf-cli oder andere mcp-tools (Websearch, Webfetch) zum Datenabruf für jedes gefilterte Modell.
- Benchmark-Suche: Suche in den Metadaten/Tags nach Benchmark-Scores (z.B. MMLU, SWE-Bench etc.).

- Base Model Fallback: Da quantisierte Modelle oft keine eigenen Benchmarks haben: Identifiziere das base_model gemäß Punkt 3. aus den Tags/Metadaten. 
Falls der Score für das quantisierte Modell nicht direkt verfügbar ist, versuche (falls möglich) die Informationen des Basismodells zu nutzen oder markiere den Score entsprechend (z.B. "Score [Base Model]").
Nutze auch https://huggingface.co/spaces/lmarena-ai/arena-leaderboard.

- Für die aktuellen Benchmark-Scores und Indices nutze die API von Artificial Analysis (AA) und von OpenRouter (API-keys als Windows-Umgebungsvariable):
a) Free-tier sibling of /api/v2/language/models. Returns the Free-shape language model response (JSON): the public subset of fields. Includes headline indices (Intelligence, Coding, Agentic), the six Capability Indexes, median performance, and input/output pricing. Excludes Pro-only fields such as the full evaluation set, token counts, blended pricing, performance percentiles, context window, parameters, modalities, licensing, and provider detail.
Accepts any valid API key (Free, Pro, or Commercial), vergleiche https://artificialanalysis.ai/data-api/docs/reference#getLanguageModelsFree. 
Beachte auch die Response Headers: https://artificialanalysis.ai/data-api/docs#response-headers und die Datenkonventionen: https://artificialanalysis.ai/data-api/docs#conventions.
b) 
 
5. Formatierung: Erstelle eine Markdown-Tabelle mit folgenden Spalten: | Publisher | Basismodell | Quantisierung | GGUF-Größe | AA Intelligence Index | AA Agentic Coding Index | .
Layout: Verwende striktes Padding, damit alle vertikalen Spaltentrennstriche '|' exakt untereinander stehen (vgl. Tabellen-Skill).

6. Speichern: Speichere die Datei als modell_uebersicht_{Datum}.md und als gleichnamige Excel-Datei im damaligen Pfad `$HOME\Documents\Computer+Handy\AI-Grundsatz_u_Prompting\Benchmarks, Modellvergleich` (historischer Zielordner der Anleitung).

