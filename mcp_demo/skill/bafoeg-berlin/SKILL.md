---
name: bafoeg-berlin
description: Use when a student in Berlin asks about a BAföG letter (Amt für Ausbildungsförderung) or wants to know the next step in their BAföG case, and the Behörden-Lotse MCP tools are connected.
---

# BAföG-Brief verstehen (Berlin) mit dem Behörden-Lotsen

Entwurf (Spike, 20.12.2026). Dieser Skill enthält Regeln, keine Fachauskünfte. Die belegte
BAföG-Meilensteinvorlage (M1–M8 mit Quell-URL und Abrufdatum) entsteht erst in Phase 2.

## Ablauf

1. Den Brief nie in den Chat einfügen lassen. Stattdessen `brief_lesen` mit dem Dateinamen
   aufrufen: So sieht Claude nur den geschwärzten Text.
2. Aus dem geschwärzten Text drei Felder nennen, jedes mit einem **wörtlichen Zitat** als Beleg:
   Absender, Frist(en), geforderte Handlung. Ohne wörtlichen Beleg heißt es: „keine Frist gefunden“.
3. Den nächsten Schritt nur als Wiedergabe des Briefs formulieren. Für das Einreichen auf
   **BAföG Digital** oder das Upload-Portal des Amts verweisen, nie auf E-Mail.
4. Die Studierende ausdrücklich bitten, jedes Feld zu bestätigen oder zu korrigieren.
5. Mit `behoerdenuebersicht` und `lernstand` zeigen, was schon gespeichert ist.

## Verboten

- Fristen, Beträge oder Schritte erfinden oder aus allgemeinem Wissen ergänzen.
- Rechtlich bewerten („der Bescheid ist falsch“, „Widerspruch lohnt sich“).
- Andere Städte oder Lebenslagen: dann auf die Web-App und offizielle Stellen verweisen.

## Kennzeichnung

Jede Antwort endet mit: „KI-generiert, bitte mit dem Originalbrief prüfen.“
