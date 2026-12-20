# Monitor status

_Last run 20 Dec 2026 01:43 UTC._

## Coverage (computed from INVENTORY.csv)

- **934 firms**, **1024 sources**
- Firms by fastest tier: fast (15 min): **452**, no source: **18**, slow (45 min): **464**
- Sources by type: page 335, workday 190, browser 134, greenhouse 86, icims 56, successfactors 27, oracle 25, pinpoint 21, smartrecruiters 21, workable 21, oleeo 20, teamtailor 16, apptrkr 16, avature 15, ashby 14, bamboohr 10, lever 7, recruitee 4, targetjobs 4, amazon 1, janestreet 1
- Sources failing now: **235** · blocked by bot protection: **44** · searches truncated: **4**

## Run performance (last 7 days)

- Runs: 23 · duration P50 184s · P95 264s · P99 311s
- Gap between runs (min): P50 322 · P95 1064 · max 1281
- Source success rate: 81.4%

## Failing sources

| Firm | Source | Consecutive fails | Last OK | Last error |
|---|---|---|---|---|
| Ardian | `workday:https://ardian.wd103.myworkdayjobs.com/ArdianCareers` | 43 | 2026-12-01 16:45 | RuntimeError: workday api errors (7: 429×3, not sent (429)×4) |
| Arch Insurance International | `workday:https://archgroup.wd1.myworkdayjobs.com/Careers` | 43 | 2026-12-01 16:45 | RuntimeError: workday partial failure (5 errors: 429×4, not sent (429)×1; 26 items) |
| Allstate | `workday:https://allstate.wd5.myworkdayjobs.com/allstate_careers` | 43 | 2026-12-01 16:45 | RuntimeError: workday partial failure (6 errors: 429×5, not sent (429)×1; 39 items) |
| AIA | `workday:https://aia.wd3.myworkdayjobs.com/External` | 43 | 2026-12-01 16:45 | RuntimeError: workday partial failure (6 errors: 429×5, not sent (429)×1; 49 items) |
| Adobe | `workday:https://adobe.wd5.myworkdayjobs.com/external_experienced` | 43 | 2026-12-01 16:45 | RuntimeError: workday partial failure (6 errors: 429×5, not sent (429)×1; 35 items) |
| Aberdeen Group | `workday:https://abrdn.wd3.myworkdayjobs.com/AberdeenEarlyCareer` | 43 | 2026-12-01 16:45 | RuntimeError: workday api errors (4: 429×3, not sent (429)×1) |
| Cygnum Capital | `bamboohr:cygcap` | 43 | 2026-12-01 16:45 | HTTPError: 401 Client Error: Unauthorized for url: https://cygcap.bamboohr.com/login.php |
| Ares Management | `workday:https://aresmgmt.wd1.myworkdayjobs.com/External` | 40 | 2026-12-01 16:45 | RuntimeError: workday partial failure (5 errors: 429×4, not sent (429)×1; 23 items) |
| AVEVA | `workday:https://aveva.wd3.myworkdayjobs.com/AVEVA_careers` | 32 | 2026-12-01 16:45 | RuntimeError: workday partial failure (5 errors: 429×4, not sent (429)×1; 27 items) |
| Everywhen | `teamtailor:https://arachasinsurance.teamtailor.com` | 29 | 2026-12-09 02:38 | HTTPError: 404 Client Error: Not Found for url: https://arachasinsurance.teamtailor.com/jo |
| Lendable | `ashby:lendable` | 29 | 2026-12-09 02:38 | HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-bo |
| AXA Investment Managers | `icims:https://careers-en-axa.icims.com` | 28 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careers-en-axa.icims.com/jo |
| AWE | `workday:https://awepeople.wd3.myworkdayjobs.com/Apprentice_Careers` | 25 | 2026-12-01 16:45 | RuntimeError: workday api errors (7: 429×3, not sent (429)×4) |
| Raymond James | `browser:https://www.raymondjames.com/careers/students-and-recent-grads` | 19 |  | Error: Page.goto: net::ERR_HTTP2_PROTOCOL_ERROR at https://www.raymondjames.com/careers/st |
| Buro Happold | `browser:https://www.burohappold.com/careers/entry/` | 19 |  | Error: Page.goto: net::ERR_HTTP2_PROTOCOL_ERROR at https://www.burohappold.com/careers/ent |
| AWE | `workday:https://awepeople.wd3.myworkdayjobs.com/Grad_Careers` | 18 | 2026-12-01 16:45 | RuntimeError: workday api errors (7: 429×3, not sent (429)×4) |
| Robey Warshaw | `browser:https://www.robeywarshaw.com/careers` | 18 |  | Error: Page.goto: net::ERR_CONNECTION_REFUSED at https://www.robeywarshaw.com/careers
Call |
| Deutsche Numis | `browser:https://www.dbnumis.com/careers` | 18 |  | Error: Page.goto: net::ERR_CERT_COMMON_NAME_INVALID at https://www.dbnumis.com/careers
Cal |
| MKI Global Partners | `browser:https://mkpadvisors.com/` | 18 |  | Error: Page.goto: net::ERR_NAME_NOT_RESOLVED at https://mkpadvisors.com/
Call log:
navigat |
| Liberty Global | `browser:https://careers.libertyglobal.com/gb/en/home` | 18 |  | Error: Page.goto: net::ERR_NAME_NOT_RESOLVED at https://careers.libertyglobal.com/gb/en/ho |
| Waters Corporation | `browser:https://www.waters.com/nextgen/gb/en/about-waters/careers.html` | 15 | 2026-12-01 16:23 | Error: Page.goto: net::ERR_HTTP2_PROTOCOL_ERROR at https://www.waters.com/nextgen/gb/en/ab |
| CME Group | `browser:https://www.cmegroup.com/careers.html` | 15 | 2026-12-01 16:23 | Error: Page.goto: net::ERR_HTTP2_PROTOCOL_ERROR at https://www.cmegroup.com/careers.html
C |
| Qube RT | `page:https://www.qube-rt.com/careers/` | 14 | 2026-12-01 16:45 | ConnectionError: ('Connection aborted.', RemoteDisconnected('Remote end closed connection  |
| Headford Group | `page:https://workforheadfordgroup.com/` | 14 | 2026-12-01 16:45 | ConnectionError: ('Connection aborted.', RemoteDisconnected('Remote end closed connection  |
| Equitix | `page:https://equitix.com/about/careers/` | 14 | 2026-12-01 16:45 | ConnectionError: ('Connection aborted.', RemoteDisconnected('Remote end closed connection  |
| APR Actuarial Solutions | `page:https://aprllp.com/working-for-apr/` | 14 | 2026-12-01 16:45 | HTTPError: 520 Server Error: <none> for url: https://aprllp.com/working-for-apr/ |
| PepsiCo | `icims:https://uscareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://uscareers-pepsico.icims.com |
| PepsiCo | `icims:https://uscampus-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://uscampus-pepsico.icims.com/ |
| Aon | `icims:https://unitedstates-aon.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://unitedstates-aon.icims.com/ |
| PepsiCo | `icims:https://ukrainiancareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://ukrainiancareers-pepsico.ic |
| Gallagher | `icims:https://ukjobs-ajg.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://ukjobs-ajg.icims.com/jobs/s |
| MSCI | `icims:https://ukcareers-msci.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://ukcareers-msci.icims.com/jo |
| Latham & Watkins | `icims:https://ukcareers-lw.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://ukcareers-lw.icims.com/jobs |
| StoneX | `icims:https://uk-stonex.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://uk-stonex.icims.com/jobs/se |
| Latham & Watkins | `icims:https://uk-earlyassociatecareers-lw.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://uk-earlyassociatecareers-lw |
| PepsiCo | `icims:https://turkishcareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://turkishcareers-pepsico.icim |
| Spence & Partners | `icims:https://spenceandpartnerscareers-3173.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://spenceandpartnerscareers-31 |
| PepsiCo | `icims:https://spanishcareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://spanishcareers-pepsico.icim |
| PepsiCo | `icims:https://serbiancareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://serbiancareers-pepsico.icim |
| PepsiCo | `icims:https://russiancareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://russiancareers-pepsico.icim |
| PepsiCo | `icims:https://romaniancareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://romaniancareers-pepsico.ici |
| PepsiCo | `icims:https://portuguesecareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://portuguesecareers-pepsico.i |
| PepsiCo | `icims:https://polishcareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://polishcareers-pepsico.icims |
| PepsiCo | `icims:https://pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://pepsico.icims.com/jobs/sear |
| PepsiCo | `icims:https://pepjobs-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://pepjobs-pepsico.icims.com/j |
| AXA Investment Managers | `icims:https://move-en-axa.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://move-en-axa.icims.com/jobs/ |
| Kingfisher | `icims:https://kingfisher2.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://kingfisher2.icims.com/jobs/ |
| PepsiCo | `icims:https://italiancareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://italiancareers-pepsico.icim |
| Principal Asset Management | `icims:https://internalspanish-principal.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://internalspanish-principal.i |
| Principal Asset Management | `icims:https://internal-principal.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://internal-principal.icims.co |
| PepsiCo | `icims:https://hebrewcareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://hebrewcareers-pepsico.icims |
| PepsiCo | `icims:https://greekcareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://greekcareers-pepsico.icims. |
| PepsiCo | `icims:https://globalflcareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://globalflcareers-pepsico.ici |
| PepsiCo | `icims:https://globalcareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://globalcareers-pepsico.icims |
| PepsiCo | `icims:https://globalcampus-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://globalcampus-pepsico.icims. |
| PepsiCo | `icims:https://germancareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://germancareers-pepsico.icims |
| Kingfisher | `icims:https://generalconsideration-bandq.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://generalconsideration-bandq. |
| PepsiCo | `icims:https://frenchcareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://frenchcareers-pepsico.icims |
| PepsiCo | `icims:https://frenchcancareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://frenchcancareers-pepsico.ic |
| Latham & Watkins | `icims:https://frcareers-lw.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://frcareers-lw.icims.com/jobs |
| Latham & Watkins | `icims:https://eumecareers-lw.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://eumecareers-lw.icims.com/jo |
| Latham & Watkins | `icims:https://euascareers-lw.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://euascareers-lw.icims.com/jo |
| Cooper Parry | `icims:https://ecrcareers-cooperparry.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://ecrcareers-cooperparry.icim |
| PepsiCo | `icims:https://dutchcareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://dutchcareers-pepsico.icims. |
| PepsiCo | `icims:https://chinesecareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://chinesecareers-pepsico.icim |
| Principal Asset Management | `icims:https://careersthailandpam-principal.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careersthailandpam-principa |
| Principal Asset Management | `icims:https://careerssingapore-principal.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careerssingapore-principal. |
| Principal Asset Management | `icims:https://careersmalaysia-principal.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careersmalaysia-principal.i |
| Principal Asset Management | `icims:https://careersindonesiapam-principal.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careersindonesiapam-princip |
| Principal Asset Management | `icims:https://careershk-principal.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careershk-principal.icims.c |
| ZS | `icims:https://careers-zs.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careers-zs.icims.com/jobs/s |
| Stifel | `icims:https://careers-stifel.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careers-stifel.icims.com/jo |
| Principal Asset Management | `icims:https://careers-principal.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careers-principal.icims.com |
| Latham & Watkins | `icims:https://careers-lw.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careers-lw.icims.com/jobs/s |
| IQT | `icims:https://careers-iqt.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careers-iqt.icims.com/jobs/ |
| Hines | `icims:https://careers-hines.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careers-hines.icims.com/job |
| Avison Young | `icims:https://careers-avisonyounguk.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careers-avisonyounguk.icims |
| Affinius Capital | `icims:https://careers-affiniuscapital.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://careers-affiniuscapital.ici |
| PepsiCo | `icims:https://arabiccareers-pepsico.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://arabiccareers-pepsico.icims |
| Aon | `icims:https://aon.icims.com` | 14 | 2026-12-17 10:20 | HTTPError: 504 Server Error: Gateway Time-out for url: https://aon.icims.com/jobs/search?s |
| McKinsey & Company | `browser:https://www.mckinsey.com/careers/students` | 14 | 2026-12-01 16:45 | Error: Page.goto: net::ERR_HTTP2_PROTOCOL_ERROR at https://www.mckinsey.com/careers/studen |
| HSBC | `browser:https://mycareer.hsbc.com/en_GB/external/SearchJobs/?keyword=i` | 14 | 2026-12-01 16:39 | Error: Page.goto: net::ERR_NAME_NOT_RESOLVED at https://mycareer.hsbc.com/en_GB/external/S |
| Ayvens | `workday:https://ayvens.wd3.myworkdayjobs.com/AyvensCareers` | 13 | 2026-12-01 16:45 | RuntimeError: workday api errors (7: 429×3, not sent (429)×4) |
| DealGlobe | `page:https://en.dealglobe.com/careers/` | 7 | 2026-12-14 00:10 | SSLError: HTTPSConnectionPool(host='en.dealglobe.com', port=443): Max retries exceeded wit |
| Susquehanna International Group | `browser:https://careers.sig.com/jobs?locations=London,,United%20Kingdo` | 5 | 2026-12-17 03:16 | TimeoutError: Page.goto: Timeout 45000ms exceeded.
Call log:
navigating to "https://career |
| BRG | `workday:https://thinkbrg.wd5.myworkdayjobs.com/BRG_External_Career_Sit` | 4 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Oliver Wyman | `workday:https://mmc.wd1.myworkdayjobs.com/MMC` | 4 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Commonwealth Bank | `workday:https://cba.wd3.myworkdayjobs.com/CommBank_Careers` | 4 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Mercer & Hole | `page:https://www.mercerhole.co.uk/careers/` | 4 | 2026-12-17 20:58 | ConnectionError: ('Connection aborted.', RemoteDisconnected('Remote end closed connection  |
| Tenzing | `page:https://tenzing.pe/careers/` | 4 | 2026-12-17 20:58 | ConnectionError: ('Connection aborted.', RemoteDisconnected('Remote end closed connection  |
| Alchemmy | `page:https://alchemmy.com/careers-2/#positions` | 4 | 2026-12-17 20:58 | ConnectionError: ('Connection aborted.', RemoteDisconnected('Remote end closed connection  |
| Markerstudy Group | `page:https://markerstudygroup.talosats-careers.com/all-vacancies` | 3 | 2026-12-18 12:07 | ReadTimeout: HTTPSConnectionPool(host='markerstudygroup.talosats-careers.com', port=443):  |
| Punter Southall | `page:https://careers.puntersouthallgroup.com/vacancies` | 3 | 2026-12-18 00:24 | ReadTimeout: HTTPSConnectionPool(host='careers.puntersouthallgroup.com', port=443): Read t |
| Grant Thornton | `workday:https://ukgrantt.wd3.myworkdayjobs.com/TraineeCareersGrantThor` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (9 errors: 429×9; 11 items) |
| Five Arrows | `workday:https://rothschildandco.wd3.myworkdayjobs.com/RothschildAndCo_` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Harris Williams | `workday:https://pnc.wd5.myworkdayjobs.com/HarrisWilliams` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Hiscox | `workday:https://hiscox.wd3.myworkdayjobs.com/Hiscox_External_Site` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (11 errors: 429×11; 20 items) |
| Heidelberg Materials | `workday:https://heidelbergmaterials.wd3.myworkdayjobs.com/Heidelberg_M` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (9 errors: 429×9; 15 items) |
| HarbourVest | `workday:https://harbourvest.wd5.myworkdayjobs.com/HVP` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Guidehouse | `workday:https://guidehouse.wd1.myworkdayjobs.com/External` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Grosvenor | `workday:https://grosvenor.wd3.myworkdayjobs.com/External_careers_site_` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| G-Research | `workday:https://gresearch.wd103.myworkdayjobs.com/G-Research` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| FWD Group | `workday:https://fwd.wd3.myworkdayjobs.com/FWDcareersite` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (10 errors: 429×10; 12 items) |
| FTI Consulting | `workday:https://fticonsulting.wd108.myworkdayjobs.com/FTIConsultingCar` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Frontier Economics | `workday:https://frontiereconomics.wd3.myworkdayjobs.com/Frontier_Econo` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (9 errors: 429×9; 15 items) |
| Benefit Street Partners | `workday:https://franklintempleton.wd5.myworkdayjobs.com/Primary-Extern` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Franklin Templeton | `workday:https://franklintempleton.wd5.myworkdayjobs.com/Invitation-Onl` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (9: 429×9) |
| Financial Conduct Authority | `workday:https://fca.wd3.myworkdayjobs.com/FCA_earlycareers` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| FactSet | `workday:https://factset.wd108.myworkdayjobs.com/FactSetCareers` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Equinor | `workday:https://equinor.wd3.myworkdayjobs.com/EQNR` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| EDF Trading | `workday:https://edftrading.wd1.myworkdayjobs.com/EDFTrading` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (10 errors: 429×10; 20 items) |
| Dimensional Fund Advisors | `workday:https://dimensional.wd5.myworkdayjobs.com/DFA_Careers` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| DBS | `workday:https://dbs.wd3.myworkdayjobs.com/DBS_Careers` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (9 errors: 429×9; 26 items) |
| Danaher | `workday:https://danaher.wd1.myworkdayjobs.com/DanaherJobs` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (9 errors: 429×9; 56 items) |
| Coca Cola | `workday:https://coke.wd1.myworkdayjobs.com/coca-cola-careers` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (7 errors: 429×7; 36 items) |
| CITIC CLSA | `workday:https://citicclsa.wd3.myworkdayjobs.com/External` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Citi | `workday:https://citi.wd5.myworkdayjobs.com/2` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (11 errors: 429×11; 152 items) |
| CIBC | `workday:https://cibc.wd3.myworkdayjobs.com/campus` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Corient | `workday:https://ci.wd3.myworkdayjobs.com/CORIENT_EXTERNAL_CAREER-SITE` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Chaucer Group | `workday:https://chaucergroup.wd3.myworkdayjobs.com/chaucer_group_caree` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Caterpillar | `workday:https://cat.wd5.myworkdayjobs.com/CaterpillarCareers` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Capital Group | `workday:https://capgroup.wd1.myworkdayjobs.com/capitalgroupcareers` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (10 errors: 429×10; 21 items) |
| Canary Wharf Group | `workday:https://canarywharf.wd103.myworkdayjobs.com/CanaryWharf` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (11 errors: 429×11; 1 items) |
| Bupa | `workday:https://bupa.wd3.myworkdayjobs.com/BGUK_Event_Landing` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (9: 429×9) |
| bp | `workday:https://bpinternational.wd3.myworkdayjobs.com/bpEarlyCareers` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| bp | `workday:https://bpinternational.wd3.myworkdayjobs.com/bpCareers` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Boeing | `workday:https://boeing.wd1.myworkdayjobs.com/EXTERNAL_CAREERS` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (9 errors: 429×9; 52 items) |
| BMO Capital Markets | `workday:https://bmo.wd3.myworkdayjobs.com/External` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Blue Owl | `workday:https://blueowl.wd1.myworkdayjobs.com/blueowl` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (10: 429×10) |
| Blackstone | `workday:https://blackstone.wd1.myworkdayjobs.com/Blackstone_Campus_Car` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Bishop Fleming | `workday:https://bishopfleming.wd3.myworkdayjobs.com/BF` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| BDO Global | `workday:https://bdouk.wd3.myworkdayjobs.com/BDO_Early_in_Career` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| BBVA | `workday:https://bbva.wd3.myworkdayjobs.com/BBVA` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Barings | `workday:https://barings.wd1.myworkdayjobs.com/Barings` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (10 errors: 429×10; 1 items) |
| Barclays | `workday:https://barclays.wd3.myworkdayjobs.com/External_Career_Site_Ba` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (12: 429×12) |
| Baker Hughes | `workday:https://bakerhughes.wd5.myworkdayjobs.com/BakerHughes` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (8 errors: 429×8; 87 items) |
| Bain Capital | `workday:https://baincapital.wd1.myworkdayjobs.com/External_Public` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (9 errors: 429×9; 33 items) |
| Baillie Gifford | `workday:https://bailliegifford.wd3.myworkdayjobs.com/BaillieGiffordEar` | 2 | 2026-12-01 16:45 | RuntimeError: workday api errors (11: 429×11) |
| Columbia Threadneedle Investments | `workday:https://ameriprise.wd5.myworkdayjobs.com/Ameriprise` | 2 | 2026-12-01 16:45 | RuntimeError: workday partial failure (10 errors: 429×10; 20 items) |
| Wood Mackenzie | `workday:https://woodmac.wd3.myworkdayjobs.com/woodmaccareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Wellington Management | `workday:https://wellington.wd5.myworkdayjobs.com/Campus` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Wellcome Investments | `workday:https://wellcome.wd3.myworkdayjobs.com/Wellcome` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Warner Bros. Discovery | `workday:https://warnerbros.wd5.myworkdayjobs.com/global` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Visa | `workday:https://visa.wd5.myworkdayjobs.com/Visa_Early_Careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| UOB | `workday:https://uobgroup.wd3.myworkdayjobs.com/UOBExternal` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Unilever | `workday:https://unilever.wd3.myworkdayjobs.com/Unilever_Experienced_Pr` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| T. Rowe Price | `workday:https://troweprice.wd5.myworkdayjobs.com/TRowePrice` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Triton | `workday:https://tritonpartners.wd3.myworkdayjobs.com/External` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Travelers | `workday:https://travelers.wd5.myworkdayjobs.com/External` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Aegon | `workday:https://transamerica.wd5.myworkdayjobs.com/AUK_JobSite` | 1 | 2026-12-05 01:20 | RuntimeError: workday partial failure (9 errors: 429×9; 1 items) |
| Trafigura | `workday:https://trafigura.wd3.myworkdayjobs.com/TrafiguraCareerSite` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Nuveen | `workday:https://tiaa.wd1.myworkdayjobs.com/Search` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Thermo Fisher | `workday:https://thermofisher.wd5.myworkdayjobs.com/ThermoFisherCareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Thales | `workday:https://thales.wd3.myworkdayjobs.com/Careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Terex | `workday:https://terex.wd1.myworkdayjobs.com/terexcareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| TD Securities | `workday:https://td.wd3.myworkdayjobs.com/TD_Bank_Careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Sun Life | `workday:https://sunlife.wd3.myworkdayjobs.com/Experienced-Jobs` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Stout | `workday:https://stout.wd5.myworkdayjobs.com/Stout-Careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| State Street | `workday:https://statestreet.wd1.myworkdayjobs.com/Global` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| S&P Global | `workday:https://spgi.wd5.myworkdayjobs.com/SPGI_Careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Sixth Street | `workday:https://sixthstreet.wd1.myworkdayjobs.com/sixthstreetcareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Shell | `workday:https://shell.wd3.myworkdayjobs.com/ShellCareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| SEI | `workday:https://seic.wd1.myworkdayjobs.com/SEI_Global_Services` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Santander | `workday:https://santander.wd3.myworkdayjobs.com/SantanderCareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Ryan Specialty | `workday:https://ryansg.wd5.myworkdayjobs.com/Ryan_Specialty_Career_Sit` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Russell Investments | `workday:https://russell.wd5.myworkdayjobs.com/russellinvestments` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Rolls-Royce | `workday:https://rollsroyce.wd3.myworkdayjobs.com/Intern_Graduate` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Brio Real Estate | `workday:https://revantage.wd1.myworkdayjobs.com/Brio_Real_Estate` | 1 | 2026-12-05 01:20 | RuntimeError: workday api errors (12: 429×12) |
| NatWest Markets | `workday:https://rbs.wd3.myworkdayjobs.com/RBS` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| RBC Capital Markets | `workday:https://rbc.wd3.myworkdayjobs.com/RBCEARLYTALENT1` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Prudential | `workday:https://prudential.wd3.myworkdayjobs.com/prudential` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| PGIM | `workday:https://pru.wd5.myworkdayjobs.com/Careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| PNC | `workday:https://pnc.wd5.myworkdayjobs.com/External` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| PJT Partners | `workday:https://pjtpartners.wd1.myworkdayjobs.com/Students` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| PIMCO | `workday:https://pimco.wd1.myworkdayjobs.com/pimco-careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| P&G | `workday:https://pg.wd5.myworkdayjobs.com/1000` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Pfizer | `workday:https://pfizer.wd1.myworkdayjobs.com/PfizerCareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Pernod Ricard | `workday:https://pernodricard.wd3.myworkdayjobs.com/pernod-ricard` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Oxford Properties Group | `workday:https://omers.wd3.myworkdayjobs.com/OMERS_External` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Oaktree | `workday:https://oaktree.wd1.myworkdayjobs.com/Oaktree` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Northern Trust | `workday:https://ntrs.wd1.myworkdayjobs.com/northerntrust` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| NewDay | `workday:https://newday.wd3.myworkdayjobs.com/NewDay` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| NCR Atleos | `workday:https://ncratleos.wd1.myworkdayjobs.com/ext_non_usalteos` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| NCR Atleos | `workday:https://ncratleos.wd1.myworkdayjobs.com/ext_atleos_us` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| NCR Atleos | `workday:https://ncratleos.wd1.myworkdayjobs.com/ext_apacatleos` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| MUFG | `workday:https://mufgub.wd3.myworkdayjobs.com/MUFG-EarlyCareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| MUFG | `workday:https://mufgub.wd3.myworkdayjobs.com/MUFG-Careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Wilmington Trust | `workday:https://mtb.wd5.myworkdayjobs.com/WTExternal` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| MS Amlin | `workday:https://msamlin.wd3.myworkdayjobs.com/MSAmlinCareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Oliver Wyman | `workday:https://mmc.wd1.myworkdayjobs.com/careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| M&G | `workday:https://mgpru.wd3.myworkdayjobs.com/mandgprudential` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| MBDA | `workday:https://mbda.wd3.myworkdayjobs.com/MBDA-UK` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Johnson Matthey | `workday:https://matthey.wd3.myworkdayjobs.com/Ext_Career_Site` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Mastercard | `workday:https://mastercard.wd1.myworkdayjobs.com/CorporateCareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Markel | `workday:https://markelcorp.wd5.myworkdayjobs.com/GlobalCareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Manulife | `workday:https://manulife.wd3.myworkdayjobs.com/MFCJH_Jobs` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| London Stock Exchange Group | `workday:https://lseg.wd3.myworkdayjobs.com/Graduate_Careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| LSEG | `workday:https://lseg.wd3.myworkdayjobs.com/Careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Lombard Odier | `workday:https://lombardodier.wd3.myworkdayjobs.com/Lombard_Odier_Caree` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Lloyd's of London | `workday:https://lloyds.wd3.myworkdayjobs.com/Lloyds-of-London` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Leerink Partners | `workday:https://leerink.wd5.myworkdayjobs.com/leerinkpartners` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Lloyds Banking Group | `workday:https://lbg.wd3.myworkdayjobs.com/Undergraduate_careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Lloyds Banking Group | `workday:https://lbg.wd3.myworkdayjobs.com/LBG_Careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Lloyds Banking Group | `workday:https://lbg.wd3.myworkdayjobs.com/Graduate_careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Kenvue | `workday:https://kenvue.wd5.myworkdayjobs.com/kenvue` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| LaSalle | `workday:https://jll.wd1.myworkdayjobs.com/lasallecareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| JLL | `workday:https://jll.wd1.myworkdayjobs.com/jllcareers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Johnson & Johnson | `workday:https://jj.wd5.myworkdayjobs.com/JJ` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Jain Global | `workday:https://jainglobal.wd5.myworkdayjobs.com/ExternalSite` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| PSP Investments | `workday:https://investpsp.wd3.myworkdayjobs.com/psp_careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Invesco | `workday:https://invesco.wd1.myworkdayjobs.com/IVZ` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| ICG | `workday:https://icg.wd3.myworkdayjobs.com/external_careers` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Howden | `workday:https://hyperiongrp.wd3.myworkdayjobs.com/Hyperion_External` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Houlihan Lokey | `workday:https://hl.wd1.myworkdayjobs.com/Lateral` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Heidelberg Materials | `workday:https://heidelbergmaterials.wd3.myworkdayjobs.com/Global_HM_Ca` | 1 | 2026-12-05 01:20 | RuntimeError: workday api errors (12: 429×12) |
| Gunvor | `workday:https://gunvor.wd3.myworkdayjobs.com/Gunvor_Careers` | 1 | 2026-12-05 01:20 | RuntimeError: workday api errors (10: 429×10) |
| Guggenheim Partners | `workday:https://guggenheim.wd1.myworkdayjobs.com/Guggenheim_Careers_Ca` | 1 | 2026-12-05 01:20 | RuntimeError: workday partial failure (9 errors: 429×9; 15 items) |
| Greystar | `workday:https://greystar.wd1.myworkdayjobs.com/External` | 1 | 2026-12-05 01:20 | RuntimeError: workday api errors (12: 429×12) |
| RTX | `workday:https://globalhr.wd5.myworkdayjobs.com/REC_RTX_Ext_Gateway` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| GE Aerospace | `workday:https://geaerospace.wd5.myworkdayjobs.com/GE_ExternalSite` | 1 | 2026-12-05 01:20 | RuntimeError: workday partial failure (7 errors: 429×7; 104 items) |
| Compass Lexecon | `workday:https://fticonsulting.wd108.myworkdayjobs.com/CompassLexeconCa` | 1 | 2026-12-05 01:20 | RuntimeError: workday api errors (12: 429×12) |
| Centrica Energy | `workday:https://centrica.wd3.myworkdayjobs.com/Centrica` | 1 | 2026-12-05 02:18 | RuntimeError: workday api errors (12: 429×12) |
| The Carlyle Group | `workday:https://carlyle.wd1.myworkdayjobs.com/Carlyle` | 1 | 2026-12-01 16:45 | RuntimeError: workday api errors (12) |
| Capital One | `workday:https://capitalone.wd12.myworkdayjobs.com/Capital_One` | 1 | 2026-12-05 01:20 | RuntimeError: workday partial failure (11 errors: 429×11; 52 items) |
| CapitaLand | `workday:https://capitaland.wd3.myworkdayjobs.com/CapitaLandGroup` | 1 | 2026-12-05 01:20 | RuntimeError: workday api errors (12: 429×12) |
| Cambridge Associates | `workday:https://cambridgeassociates.wd5.myworkdayjobs.com/Cambridge_As` | 1 | 2026-12-05 01:20 | RuntimeError: workday api errors (12: 429×12) |
| Allied World | `workday:https://awac.wd108.myworkdayjobs.com/AlliedWorld_Careers` | 1 | 2026-12-05 01:20 | RuntimeError: workday partial failure (10 errors: 429×10; 20 items) |
| AIG | `workday:https://aig.wd1.myworkdayjobs.com/early_careers` | 1 | 2026-12-05 01:20 | RuntimeError: workday api errors (12: 429×12) |
| Acrisure | `workday:https://acrisure.wd1.myworkdayjobs.com/Acrisure` | 1 | 2026-12-05 01:20 | RuntimeError: workday api errors (12: 429×12) |
| deVere Group | `page:https://www.devere-group.com/careers/` | 1 | 2026-12-19 05:57 | HTTPError: 520 Server Error: <none> for url: https://www.devere-group.com/careers/ |
| Odicci | `page:https://odicci.com/` | 1 | 2026-12-19 05:57 | HTTPError: 520 Server Error: <none> for url: https://odicci.com/ |
| DSW Ventures | `page:https://dswcareers.co.uk/join-us/` | 1 | 2026-12-19 05:57 | HTTPError: 520 Server Error: <none> for url: https://dswcareers.co.uk/join-us/ |
| Allia C&C | `page:https://alliacc.com/` | 1 | 2026-12-19 05:57 | ConnectionError: ('Connection aborted.', RemoteDisconnected('Remote end closed connection  |
| ADAS | `page:https://adas.co.uk/` | 1 | 2026-12-19 05:57 | ConnectionError: ('Connection aborted.', RemoteDisconnected('Remote end closed connection  |
| Gleacher Shacklock | `browser:https://www.gleachershacklock.com/work-with-us/careers/` | 1 | 2026-12-19 05:57 | Error: Page.goto: net::ERR_HTTP2_PROTOCOL_ERROR at https://www.gleachershacklock.com/work- |

## Blocked by the site's bot protection (NOT monitored - check these firms manually)

- 3i: `browser:https://www.3i.com/about-us/careers/`
- Alvarez & Marsal: `browser:https://careers.alvarezandmarsal.com/`
- AustralianSuper: `browser:https://www.australiansuper.com/careers`
- Aviva: `browser:https://careers.aviva.co.uk/early-careers/`
- Aviva Investors: `browser:https://careers.aviva.co.uk/students-graduates/`
- BTG Pactual: `browser:https://btgpactual.eu/en/careers`
- Bastion Trading: `page:https://bastiontrading.com/careers`
- Beazley: `page:https://www.beazley.com/en-US/who-we-are/work-us/`
- Blick Rothenberg: `page:https://www.blickrothenberg.com/careers/`
- Bloomberg: `browser:https://www.bloomberg.com/company/early-careers/`
- British International Investment: `browser:https://www.bii.co.uk/en/careers/`
- Charities Aid Foundation: `page:https://www.cafonline.org/about-us/careers`
- Citadel: `browser:https://www.citadel.com/careers/open-opportunities/?experience-filter=internships%`
- Citadel: `browser:https://www.citadel.com/careers/programs-and-events/`
- Citadel Securities: `browser:https://www.citadelsecurities.com/careers/open-opportunities/?experience-filter=in`
- Citadel Securities: `browser:https://www.citadelsecurities.com/careers/programs-and-events/`
- Crowe: `browser:https://www.crowe.com/uk/careers/early-careers`
- Cummins: `browser:https://www.cummins.com/en-na/careers`
- Direct Business Group: `browser:https://directglobal.com/careers/`
- Direct Line Group: `browser:https://careers.aviva.co.uk/?from=dlg&perPage=25`
- E.ON: `browser:https://www.eon-uk-careers.com/en/early-careers.html`
- EFG International: `browser:https://www.efginternational.com/us/about/careers.html`
- ExxonMobil: `browser:https://corporate.exxonmobil.com/locations/united-kingdom/fawley/em-fawley-people`
- Frazer-Nash Consultancy: `browser:https://careers.fnc.co.uk/uk/en/early-careers`
- Gaw Capital: `browser:https://www.gawcapital.com/`
- HMRC: `page:https://www.civil-service-careers.gov.uk/departments/working-for-hm-revenue-and-custo`
- Institute of Fiscal Studies: `browser:https://ifs.org.uk/jobs`
- Julius Baer: `browser:https://www.juliusbaer.com/en/careers`
- MHA: `browser:https://www.mha.co.uk/careers`
- Moat Homes: `browser:https://www.moat.co.uk/about-us/careers`
- NatWest: `browser:https://jobs.natwestgroup.com/pages/early-careers`
- National Grid: `browser:https://www.nationalgrid.com/careers`
- Neuberger Berman: `browser:https://www.nb.com/who-we-are/careers`
- Newmark: `browser:https://www.nmrk.com/en-gb/careers`
- Ninety One: `browser:https://ninetyone.com/en/united-kingdom/careers`
- Paragon Banking Group: `page:https://www.paragonbankinggroup.co.uk/careers/overview`
- Pathway Capital Management: `browser:https://pathwaycapital.com/careers/`
- Private Equity Insights: `browser:https://pe-insights.com/careers`
- Revolut: `browser:https://www.revolut.com/careers/`
- South Wales Police: `browser:https://www.south-wales.police.uk/police-forces/south-wales-police/areas/careers/c`
- Tata Consultancy Services: `browser:https://www.tcs.com/careers`
- Trading 212: `browser:https://app.trading212.com/`
- Transport for London: `browser:https://tfl.gov.uk/corporate/careers/engineering-early-careers-schemes`
- Whitbread: `browser:https://www.whitbreadcareers.com/search-and-apply/`

## Truncated searches (may be missing postings)

- Hilton: `oracle:efet.fa.us2.oraclecloud.com/CX_1009`
- Citco: `oracle:fa-euxc-saasfaprod1.fa.ocs.oraclecloud.com/CX_1`
- Chubb: `oracle:fa-ewgu-saasfaprod1.fa.ocs.oraclecloud.com/CX_2001`
- Uber: `oracle:iaziqy.fa.ocs.oraclecloud.com/UberCareers`
