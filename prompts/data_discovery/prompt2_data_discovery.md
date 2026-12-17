I'm on a university data science team. Our goal: at 23:00 on day D, predict whether a Montréal hospital's ER stretcher occupancy at 08:00 on day D+1 will be above 100% (binary classification, metric F1).

We collected the files below. For each file I give the size, the row count, the header, and the first 5 data rows. You have NOT seen the full files.

Please do Stage 0 (data discovery):
1. Which of these sources are useful for the task, which are not, and why? Is any source missing that we should look for?
2. For each file: what one row represents, each column's likely type, and which columns you expect to have nulls or placeholder values.
3. What you expect the distributions to look like for the key columns (stretcher occupancy %, waiting, present, weather temperature and precipitation), including whether occupancy above 100% is an error or real.
4. Data quality risks: encoding, aggregate/total rows, duplicates, time coverage, hospitals with no data.
5. The join keys between the files.
Mark clearly which statements come from the sample rows and which are guesses.

### er-hourly.csv  (20788 KB, 160292 data rows)
```
ts_local,facility_id,facility_name,region_code,region_name,slug,stretcher_occupancy_pct,waiting,present
2026-09-02T06:00,12475976,HÔPITAL DU SACRÉ-COEUR-DE-MONTRÉAL,06,Montréal,hopital-du-sacre-coeur-de-montreal,,,
2026-09-02T06:00,12934659,HÔPITAL MAISONNEUVE-ROSEMONT,06,Montréal,hopital-maisonneuve-rosemont,111,37,93
2026-09-02T06:00,51216687,CHUS - HÔPITAL FLEURIMONT,05,Estrie,chus-hopital-fleurimont,78,14,43
2026-09-02T06:00,51216695,CHUS - HÔTEL-DIEU DE SHERBROOKE,05,Estrie,chus-hotel-dieu-de-sherbrooke,95,7,51
2026-09-02T06:00,51217529,HÔPITAL DU SAINT-SACREMENT,03,Capitale-Nationale,hopital-du-saint-sacrement,95,0,22
```

### facilities.csv  (28 KB, 120 data rows)
```
id,name,establishment,region_code,region_name,address,lat,lng,slug
51218352,CENTRE HOSPITALIER RÉGIONAL DU GRAND-PORTAGE,SANTÉ QUÉBEC BAS-SAINT-LAURENT,01,Bas-Saint-Laurent,"75, rue Saint-Henri, Rivière-du-Loup, G5R2A4",47.81869888305664,-69.54029846191406,centre-hospitalier-regional-du-grand-portage
51218980,HÔPITAL DE MATANE,SANTÉ QUÉBEC BAS-SAINT-LAURENT,01,Bas-Saint-Laurent,"333, rue Thibault, Matane, G4W2W5",48.84360122680664,-67.52439880371094,hopital-de-matane
51219418,CLSC DE POHÉNÉGAMOOK,SANTÉ QUÉBEC BAS-SAINT-LAURENT,01,Bas-Saint-Laurent,"1922, rue Saint-Vallier, Pohénégamook, G0L1J0",47.48979949951172,-69.28130340576172,clsc-de-pohenegamook
51221141,HÔPITAL NOTRE-DAME-DE-FATIMA,SANTÉ QUÉBEC BAS-SAINT-LAURENT,01,Bas-Saint-Laurent,"1201, 6e Avenue Pilote, La Pocatière, G0R1Z0",47.37179946899414,-70.02619934082031,hopital-notre-dame-de-fatima
51221877,HÔPITAL DE NOTRE-DAME-DU-LAC,SANTÉ QUÉBEC BAS-SAINT-LAURENT,01,Bas-Saint-Laurent,"58, rue de l'Église, Témiscouata-sur-le-Lac, G0L1X0",47.61240005493164,-68.79930114746094,hopital-de-notre-dame-du-lac
```

### hourly_er_nbpers_2026-10-29_1158.csv  (28 KB, 137 data rows)
```
RSS,Region,Nom_etablissement,Nom_installation,No_permis_installation,Nombre_de_civieres_fonctionnelles,Nombre_de_civieres_occupees				      ,Nombre_de_patients_sur_civiere_plus_de_24_heures,Nombre_de_patients_sur_civiere_plus_de_48_heures,Nombre_total_de_patients_presents_a_lurgence				      ,Nombre_total_de_patients_en_attente_de_PEC,DMS_sur_civiere,DMS_ambulatoire,DMS_sur_civiere_horaire,DMS_ambulatoire_horaire				      ,Heure_de_l'extraction_(image), Mise_a_jour
01,Bas-Saint-Laurent,Total régional,Total régional, ,52,45,2,0,111,43,10.6192783505154,3.67837662337662,10:37,3:40,11:00:00,2026-10-29T11:45
01,Bas-Saint-Laurent,SANTÉ QUÉBEC BAS-SAINT-LAURENT,CENTRE HOSPITALIER RÉGIONAL DU GRAND-PORTAGE,51218352,9,8,0,0,16,4,11.97,3.46,11:58,3:27,11:00:00,2026-10-29T11:45
01,Bas-Saint-Laurent,SANTÉ QUÉBEC BAS-SAINT-LAURENT,HÔPITAL DE MATANE,51218980,7,3,0,0,14,8,4.68,4.28,4:40,4:16,11:00:00,2026-10-29T11:45
01,Bas-Saint-Laurent,SANTÉ QUÉBEC BAS-SAINT-LAURENT,CLSC DE POHÉNÉGAMOOK,51219418,3,0,0,0,3,0,0,1.13,0:00,1:07,11:00:00,2026-10-29T11:45
01,Bas-Saint-Laurent,SANTÉ QUÉBEC BAS-SAINT-LAURENT,HÔPITAL NOTRE-DAME-DE-FATIMA,51221141,7,6,0,0,14,7,4.61,2.87,4:36,2:52,11:00:00,2026-10-29T11:45
```

### cumulative_er.csv  (200 KB, 787 data rows)
```
annee,cumul_periode,rss,region,nom_etablissement,nom_installation,no_permis_installation,nb_visites_total,nb_usagers_75ans_et_plus_total,nb_usagers_sante_mentale_total,dms_total,nb_usagers_pec_total,delai_pec_total,nb_visites_ambulatoire,nb_usagers_75ans_et_plus_amb,nb_usagers_sante_mentale_amb,dms_ambulatoire,nb_usagers_pec_ambulatoire,delai_pec_ambulatoire,nb_visites_sur_civiere,nb_usagers_sur_civiere_plus_24h,nb_usagers_sur_civiere_plus_48h,dms_sur_civiere,nb_usagers_pec_sur_civiere,delai_pec_sur_civiere,nb_usagers_75ans_et_plus_civ,nb_usagers_sante_mentale_civ
2022-2023,5,99,Total provincial,Total provincial,Total provincial,,1364024,202852,77650,8.7588668837,1080587,2.7864464854,943907,76211,31709,4.8327131851,665151,3.3056717167,420117,97475,29256,17.580038032,415436,1.9551194414,126641,45941
2023-2024,5,99,Total provincial,Total provincial,Total provincial,,1316559,212188,77231,8.6140819699,1067162,2.7212018885,886599,82193,30315,4.7829502762,641773,3.2195549993,429960,92512,22839,16.514066918,425389,1.9693498872,129995,46916
2024-2025,5,99,Total provincial,Total provincial,Total provincial,,1496075,246408,87302,8.6481481103,1204651,2.9678877375,1007330,95487,34048,4.9903016453,721580,3.5255868438,488745,102493,23124,16.187168417,483071,2.1348331324,150921,53254
2025-2026,5,99,Total provincial,Total provincial,Total provincial,,1444220,249848,86253,8.5092802135,1169097,2.7718066703,957676,97243,32980,4.7493108928,688084,3.2490622039,486544,96373,21233,15.910116272,481013,2.0890976861,152605,53273
2026-2027,5,99,Total provincial,Total provincial,Total provincial,,1330782,236698,78859,8.9364569909,1060000,2.984281744,891186,96098,30655,4.9746695406,625432,3.4552732751,439596,96379,22510,16.968125866,434568,2.3064288526,140600,48204
```

### weather_daily_51157_2026.csv  (64 KB, 365 data rows)
```
"Longitude (x)","Latitude (y)","Station Name","Climate ID","Date/Time","Year","Month","Day","Data Quality","Max Temp (°C)","Max Temp Flag","Min Temp (°C)","Min Temp Flag","Mean Temp (°C)","Mean Temp Flag","Heat Deg Days (°C)","Heat Deg Days Flag","Cool Deg Days (°C)","Cool Deg Days Flag","Total Rain (mm)","Total Rain Flag","Total Snow (cm)","Total Snow Flag","Total Precip (mm)","Total Precip Flag","Snow on Grnd (cm)","Snow on Grnd Flag","Dir of Max Gust (10s deg)","Dir of Max Gust Flag","Spd of Max Gust (km/h)","Spd of Max Gust Flag"
"-73.74","45.47","MONTREAL INTL A","7025251","2026-01-01","2026","01","01","","-9.6","","-22.5","","-16.1","","34.1","","0.0","","0.0","","5.6","","3.0","","11","","28","","46",""
"-73.74","45.47","MONTREAL INTL A","7025251","2026-01-02","2026","01","02","","-10.8","","-24.8","","-17.8","","35.8","","0.0","","0.0","","0.0","T","0.0","T","10","","27","","37",""
"-73.74","45.47","MONTREAL INTL A","7025251","2026-01-03","2026","01","03","","-12.1","","-16.6","","-14.4","","32.4","","0.0","","0.0","","0.2","","0.2","","10","","","M","","M"
"-73.74","45.47","MONTREAL INTL A","7025251","2026-01-04","2026","01","04","","-11.7","","-18.8","","-15.3","","33.3","","0.0","","0.0","","0.0","","0.0","","9","","","M","","M"
"-73.74","45.47","MONTREAL INTL A","7025251","2026-01-05","2026","01","05","","-10.9","","-19.4","","-15.2","","33.2","","0.0","","0.0","","1.8","","1.8","","9","","5","","32",""
```

Also: 4 more weather files with the same columns for 2022, 2023, 2024, 2025 (365-366 rows each).
