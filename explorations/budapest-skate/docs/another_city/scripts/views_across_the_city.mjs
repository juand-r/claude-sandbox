// Thirty places all over Budapest with hour, day of the year and weather, as they were looked at before version 5 was published.  Make the same list for your city.
//   node docs/another_city/scripts/views_across_the_city.mjs views.json;  node tools/shot.mjs --list views.json <folder>
// name, x, z, yaw, degrees up, hour, day of the year, weather, height above the sea if it is not eye height
import fs from 'node:fs';
const named = [
 ['n_andrassy',1620,-640,60,3,17,200,'fair'],['n_oktogon',1777,-801,235,2,11,110,'clear'],['n_deak',870,40,30,4,12,285,'overcast'],['n_blaha',2300,60,300,4,9,60,'clear'],['n_kalvin',1420,900,20,4,14,130,'fair'],
 ['n_ferenc',1900,1500,330,3,16,230,'clear'],['n_keleti',3150,-150,80,3,8,20,'overcast'],['n_moricz',900,2600,200,3,12,170,'clear'],['n_etele',-865,3757,100,3,15,300,'fair'],['n_szellk',-1100,-950,60,3,13,170,'clear'],
 ['n_szentl',-350,-420,20,5,10,240,'fair'],['n_fo',-110,-900,350,3,11,100,'clear'],['n_bem',-60,-1500,340,3,18.5,100,'clear'],['n_kolosy',-250,-3200,350,3,12,170,'overcast'],['n_obuda',150,-5000,20,3,14,170,'clear'],
 ['n_margit',700,-2900,10,2,12,120,'clear'],['n_ujlip',860,-2280,22,5,11,200,'clear'],['n_lehel',1560,-2350,30,3,16,30,'overcast'],['n_hero',2700,-1780,70,3,12,250,'fair'],['n_zuglo',4300,-1300,90,3,10,130,'clear'],
 ['n_kobanya',6800,1100,40,3,13,190,'fair'],['n_nepliget',4300,1700,180,2,15,280,'clear'],['n_gellert',640,1000,6,-13,12,170,'fair',178],['n_nightb',200,-50,100,2,21.5,170,'clear'],['n_nightk',2300,-60,300,3,20,330,'overcast'],
 ['n_angyal',2700,-4400,20,3,12,170,'clear'],['n_ferihegyi',6000,800,120,2,12,80,'fair'],['n_lagym',1500,3900,300,2,17,260,'clear'],['n_farkas',-2500,2300,40,3,11,150,'clear'],['n_rozsad',-1600,-2100,60,3,14,130,'fair']];
fs.writeFileSync(process.argv[2], JSON.stringify(named.map(([name,x,z,yaw,up,hour,day,weather,h])=>({name,at:`${x},${h??'+1.7'},${z}`,look:`${yaw},${up}`,fov:65,hour,day,weather}))));
