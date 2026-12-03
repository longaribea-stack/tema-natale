# Tema natale Jyotish · beatricelongari.com

Pagina a passaggi e API che calcolano il kundli siderale (ayanamsa Lahiri, case per
segno intero, carta nord-indiana) e restituiscono:

- carta in stile tradizionale con linee curve e sigle AS, SU, MO, MA, ME, JP, VE, SA, RA, KE (retrogradi sottolineati)
- Ascendente e Luna letti in chiave vedica: segno, casa (per la Luna) e posizione del signore del segno
  (casa, segno, dignità, retrogradazione, combustione, pianeti accanto)
- janma nakshatra (nakshatra della Luna) e tabella dei pianeti nei nakshatra
- Vimshottari Mahadasha con le Antardasha del periodo in corso
- invio del contatto a MailerLite (email, nome, compleanno e dati astrologici)

## Contenuto

```
app/
  main.py         server e indirizzi
  calcolo.py      calcoli astronomici e dasha (Swiss Ephemeris)
  carta_svg.py    disegno della carta
  mailerlite.py   invio dei contatti a MailerLite
  testi.json      testi dei segni (Ascendente, Luna, Sole), nakshatra, dasha, invito finale
  testi_lettura.json  testi del signore del segno: pianeti, case, dignità, signore in ogni casa
  interpretazione.py  compone la lettura (signore, dignità, retrogradazione, combustione, congiunzioni)
  static/index.html   la pagina che vedono le persone
  static/fonts/   (vuota) qui vanno i caratteri del sito, vedi sotto
requirements.txt, Dockerfile
```

## 1. Preparare MailerLite

1. **Campi** (Iscritti → Campi → Crea campo). Crea questi campi; la *chiave* è quella
   che MailerLite genera dal nome, quindi usa esattamente questi nomi:

   | Nome campo          | Tipo  |
   |---------------------|-------|
   | compleanno          | Data  |
   | ora_nascita         | Testo |
   | luogo_nascita       | Testo |
   | ascendente          | Testo |
   | luna                | Testo |
   | sole                | Testo |
   | nakshatra           | Testo |
   | mahadasha           | Testo |
   | consenso_marketing  | Testo |

   Il nome della persona va nel campo predefinito *Name*. I campi che non crei vengono
   semplicemente ignorati, quindi puoi anche crearne solo alcuni.

2. **Gruppi**: crea un gruppo "Tema natale" (tutte le persone che calcolano il tema) e un
   gruppo "Newsletter" (solo chi spunta il consenso alla newsletter). L'ID di ogni gruppo
   compare nell'indirizzo della pagina del gruppo.

3. **Chiave API**: Integrazioni → API → Genera nuovo token.

4. **Automazioni**: per gli auguri usa il trigger *Anniversario di una data* sul campo
   `compleanno`, applicato al gruppo **Newsletter**. Con i campi `ascendente`, `luna`,
   `sole` puoi creare segmenti e personalizzare le email (es. `{$luna}`).

## 2. Impostazioni (variabili d'ambiente)

| Variabile                    | A cosa serve |
|------------------------------|--------------|
| `MAILERLITE_API_KEY`         | il token del punto 3 |
| `MAILERLITE_GRUPPO_TEMA`     | ID del gruppo "Tema natale" |
| `MAILERLITE_GRUPPO_NEWSLETTER` | ID del gruppo "Newsletter" |
| `EMAIL_OBBLIGATORIA`         | `si` (predefinito) o `no` |
| `PRIVACY_URL`                | link all'informativa (predefinito: la tua privacy policy) |
| `ALLOWED_ORIGINS`            | domini autorizzati, es. `https://beatricelongari.com` |
| `LIMITE_RICHIESTE`           | calcoli massimi ogni 10 minuti per persona (predefinito 30) |

Se MailerLite non risponde, il tema viene comunque mostrato: l'errore finisce solo nei log.

## 3. Metterla online

1. Carica questa cartella su un repository GitHub.
2. Collegalo a un servizio come Render, Railway o Fly.io (leggono il `Dockerfile` da soli)
   e inserisci le variabili d'ambiente.
3. Collegala al sito, in uno di questi due modi:
   - **sottodominio** (consigliato): la tua webdesigner punta, ad esempio,
     `tema.beatricelongari.com` al servizio: la pagina è già completa così com'è;
   - **dentro una pagina WordPress**, con un blocco HTML:
     `<iframe src="https://tema.beatricelongari.com" style="width:100%;height:100vh;border:0"></iframe>`

**Caratteri**: la pagina usa Romas Vontela e Lenia Sans prendendoli dal sito. Se su un altro
dominio non si caricano, copia in `app/static/fonts/` i file `romas-vontela.woff2`,
`leniasans-light.ttf`, `leniasans-medium.ttf`, `leniasans-bold.ttf` (sono già sul tuo sito,
in *wp-content/uploads*). La tua webdesigner sa dove trovarli.

## Provarla sul computer

```
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Apri http://localhost:8000 (documentazione tecnica: http://localhost:8000/docs).

## Note

- Ora di nascita: l'Ascendente cambia segno circa ogni due ore. Il fuso orario e l'ora legale
  storica vengono dedotti dal luogo.
- Dasha: Vimshottari dal nakshatra della Luna, anno di 365,2425 giorni (i software possono
  differire di qualche giorno a seconda della convenzione).
- La ricerca della città usa OpenStreetMap (Nominatim), gratuito per un uso moderato.
- **Privacy**: la pagina chiede la presa visione dell'informativa (obbligatoria per avere il tema)
  e un consenso separato e facoltativo per la newsletter. Nell'informativa conviene citare
  MailerLite e il trattamento di data, ora e luogo di nascita.
- **Licenza**: Swiss Ephemeris è distribuita con licenza AGPL. Se offri il servizio al pubblico
  devi rendere disponibile il codice sorgente, oppure acquistare la licenza professionale da
  Astrodienst.
