import cv2,numpy as np,sys,os
from scipy import ndimage as ni
from scipy.fft import dctn,idctn
from depth import depth,load
G=lambda x,s:cv2.GaussianBlur(x,(0,0),s)
yy,xx=np.mgrid[0:512,0:512];RR0=np.hypot(xx-255.5,yy-255.5)/256
import json,re
_x=open('../../public/index.html',encoding='utf-8').read();SH={int(k):json.loads(v) for k,v in re.findall(r'"(\d+)":(\{"ar"[^{}]*\})',_x[_x.index('const SHAPES = '):_x.index('const loadShapes')])}
def loads(i,s,bg=128):   # фигурная монета: настоящие пропорции, поля до квадрата 512
    m=cv2.imread(f'../../img/i/f/{i}{s}.webp',-1);m=np.dstack([m,np.full(m.shape[:2],255,np.uint8)]) if m.shape[2]==3 else m;ar=SH[i]['ar'];w,h=(512,round(512/ar)) if ar>=1 else (round(512*ar),512)
    m=cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA if m.shape[1]>=w and m.shape[0]>=h else cv2.INTER_CUBIC);o=np.zeros((512,512,4),np.uint8);y,x=(512-h)//2,(512-w)//2;o[y:y+h,x:x+w]=m
    a=o[...,3:]/255.;return (o[...,:3]*a+bg*(1-a)).astype(np.uint8),o[...,3]
def ld(i,s,bg=128): return loads(i,s,bg) if i in SH else load(i,s,bg=bg)
def ring(i,al):   # «радиус» точки: 1 на краю, меньше к середине — по расстоянию до края самой формы
    if i not in SH: return RR0
    a=cv2.copyMakeBorder((al>128).astype(np.uint8),1,1,1,1,cv2.BORDER_CONSTANT);d=cv2.distanceTransform(a,cv2.DIST_L2,5)[1:-1,1:-1];ar=SH[i]['ar'];return 1-d/(256*min(ar,1/ar))
def poisson(gx,gy):
    f=np.zeros_like(gx);f[:,:-1]+=gx[:,:-1];f[:,1:]-=gx[:,:-1];f[:-1]+=gy[:-1];f[1:]-=gy[:-1]
    F=dctn(f,norm='ortho');h,w=f.shape;L=2*np.cos(np.pi*np.arange(w)/w)[None]+2*np.cos(np.pi*np.arange(h)/h)[:,None]-4;L[0,0]=1;F/=L;F[0,0]=0;return idctn(F,norm='ortho')
def dep(im):   # среднее по цвету, серому и зеркалу — устойчивее к краске
    g=cv2.cvtColor(im,6);g3=np.dstack([g]*3);r=[]
    for a in (im[...,::-1],g3):
        for f in (0,1):
            d=depth(np.ascontiguousarray(a[:,::-1]) if f else a);d=d[:,::-1] if f else d;r.append((d-np.median(d))/(d.std()+1e-6))
    return np.mean(r,0).astype(np.float32)
NOF=set('30b 58b 53b 131b 7b 9b 256b 277b 269b 199b 2a 43a 106a 107a 109a 108a 111a 33a 146a 123a 137a 173a 32a 74a 292a 282a 240a 221a 218a 249a 293a 549a 569a 507a 563a 303b 405b 423b 423a 354a 303a 278a 217a 224b 224a'.split())   # здесь лицо того же тона, что фон: фон не выделяем
PRINT=set('278b 287a 302b 319b 325b 329b 337b 248b 31b 257b'.split())   # картина напечатана на ровной поверхности: рельефа почти нет
NOF|=PRINT
NOF|=set('10021a 10015b 10016b 10014b 10074a 10075a 10076a 10079a 10080a 10081a 10082a 10083a 10051b 10096a 10094a 10095a 10007b 10008b'.split())
NOF|={k+'b' for k in '821 827 843 846 866 871 912 891 1254 1257 1288 1304 1296 1297 1418 1272 1401 1444 1456 1457 1468 1482 1484 1492 1512 1513 1527 1544 1562 1580 1582 1583 1594 1595 1596 8458 8491 8498 8533 8576 8578 8593 837 840 1477 1378'.split()};NOF|={k+'b' for k in '1240 1153 1155 1157 1158 1161 626 646 650 653 669 683 685 686 688 690 691 695 696 704 708 710 719 723 725 740 758 765 774 776 777 780 781 1098 1099 1100 1101 1102 1103 1104 1105 1106 1107 1108 1109 1110 1111 1112 1113 1114 1115 1116 1117 1118 1119 1139 1154 1156 1159 1160 1163 1164 1170 1178 1247'.split()};NOF|={k+'a' for k in '680 1170 1173 1175 1176 1178 1181 1183 1184 1194 571 584 585 586 588 640 654 666 669 672 674 690 691 693 694 698 699 701 723 754 758 759 771 776 777 778 779 1089 1095 1232 1240 1235 1097 1098 1099 1100 1101 1102 1103 1116 1117 1118 1119 1105 1110 1112'.split()};NOF|=set('''6248b 6249b 4542a 4543a 4542b 4543b 4788a 4789a 4796a 4853a 4854a 4574b 4575b 4586b 4588b 4593b 4595b 4603b 4604b 4605b 4600b 4601b 4608b 4496b 4498b 4509b 4513b 4519b 4524b 4527b 4533b 4544b 4556b 4599b 4611b 4615b 4620b 4622b 4624b 4634b 4645b 4648b 4657b 4658b 4659b 4660b 4662b 4664b 4669b 4671b 4673b 4679b 4693b 4694b 4695b 4704b 4709b 4732b 4733b 4734b 4739b 4742b 4743b 4744b 4745b 4751b 4758b 4759b 4760b 4796b 4797b 4802b 4804b 4806b 4814b 4816b 4817b 4818b 4819b 4820b 4821b 4822b 4824b 4826b 4827b 4830b 4833b 4834b 4835b 4836b 4837b 4857b 4860b 4862b 4870b 4871b 6233b 6234b 6243b 6244b 6245b 6251b 6253b 6254b 6261b 6267b 6275b 4496a 4499a 4538a 4546a 4556a 4559a 4576a 4606a 4611a 4621a 4638a 4657a 4659a 4660a 4662a 4663a 4687a 4749a 4755a 4759a 4777a 4785a 4786a 4792a 4798a 4810a 4811a 4812a 4828a 4833a 4836a 4837a 4842a 4843a 4844a 4845a 4846a 4862a 4863a 4864a 6240a 6241a 6242a 6243a 6244a 6245a 6248a 6249a 6251a 6252a 6253a 6254a 6255a 6261a 6266a 6273a 6276a'''.split());NOF|=set('''920b 923b 924b 927b 931b 932b 947b 955b 983b 984b 987b 991b 993b 995b 999b 1002b 1005b 1008b 1010b 1011b 1013b 1031b 1032b 1038b 1039b 1040b 1050b 1051b 1052b 1057b 1062b 1071b 1072b 1073b 1074b 1076b 1077b 1078b 1611b 1614b 1629b 1734b 1735b 1736b 1766b 1767b 1768b 1771b 1950b 1983b 1985b 1986b 1990b 2025b 2044b 2047b 2051b 2070b 2071b 2072b 2073b 2074b 2075b 2076b 2078b 2081b 2091b 2093b 2102b 2103b 2104b 2105b 2106b 2107b 924a 963a 964a 966a 967a 977a 998a 942a 943a 944a 945a 948a 949a 950a 951a 956a 957a 970a 971a 972a 973a 1073a 1074a 1641a 1646a 1648a 1650a 1655a 1657a 1712a 1714a 1667a 1636a 1665a 1678a 1672a 1673a 1674a 1675a 1676a 1766a 1769a 1770a 1771a 1848a 2042a 2062a 2064a 2086a 2090a 2095a 2097a 2102a 2103a 2104a 2105a 2106a 2107a'''.split());NOF|=set('''2120b 2134b 2146b 2147b 2148b 2150b 2185b 2186b 2206b 2207b 2208b 2220b 2225b 2262b 2266b 2267b 2269b 2270b 2298b 2299b 2301b 2308b 2309b 2453b 2458b 2463b 2464b 2475b 2489b 2494b 2501b 2504b 2513b 2515b 2521b 2528b 2532b 2536b 2364b 2365b 2366b 2400b 2436b 2413b 2450b 2500b 2548b 2549b 2558b 2559b 2560b 2561b 2565b 2578b 2606b 2608b 2143a 2146a 2147a 2148a 2206a 2214a 2223a 2277a 2427a 2488a 2205a 2207a 2412a 2370a 2376a 2392a 2423a'''.split());NOF|=set('''2620b 2621b 2622b 2623b 2625b 2626b 2631b 2654b 2739b 2741b 2742b 2744b 2745b 2773b 2774b 2775b 2776b 2777b 2778b 2779b 2780b 2782b 2824b 2825b 2850b 2860b 2944b 2973b 2975b 2976b 3010b 3025b 3093b 3097b'''.split());NOF|=set('2726a 2744a 2745a 2778a 2779a 2811a 2973a'.split());NOF|=set('3142b 3222b 3207b 3335b 3336b 3356b 3357b 3395b 3393b 3412b 3493b 3502b 3539b 3579b 3588b 3589b 3590b 3592b'.split());NOF|=set('3757b 3902b 3912b 3913b 3917b 3919b 3921b 3923b 3934b 3943b 3944b 3947b 3948b 3995b 4022b 4038b 4041b 4104b 3713a 3809a 4080a 4086a 4099a 4101a 4103a'.split());NOF|=set('9169b 6067b 5936a 5936b 9080b 9104a 9125a 9693b 7462b 9285b 9304b 9533b 9638b 7436b 7448b 7455b 7458b 7504b 7433b 7807a 8091b 8112b 8156b 5575a 5569a 5574a 5763b 5764b 4984b 4985b 5217b 5218b 5256b 5171b 5182b 4959b 4313b 4461a 4227b 4458a 4459a 4433b 4434b 4123a 4125a 4127a 4168a 4170a 4172a 4251a 4285a 4427a 4471a 4112b 4133b 4124b 4128b 4168b 4201b 4307b 4340b 4351b 4402b 4403b 4455b 4464b'.split());NOF|={'3339b'}|{f'{i}a' for i in (2186,2188)}|{'2410b','2313b','2300b','2229b','1061b','1982b','1617a','1618a','1619a'}|{f'{i}a' for i in range(1981,1988)};PRINT|={'8605a','8605b'};NOF|=set('''799a 804a 806a 807a 808a 810a 812a 813a 814a 815a 816a 817a 818a 819a 820a 825a 826a 827a 828a 829a 832a 842a 845a 846a 851a 853a 856a 858a 860a 861a 870a 872a 875a 878a 881a 891a 893a 894a 913a 917a 1259a 1260a 1261a 1265a 1288a 1289a 1296a 1297a 1301a 1303a 1304a 1309a 1310a 1311a 1320a 1329a 1341a 1343a 1344a 1345a 1347a 1350a 1363a 1364a 1365a 1366a 1370a 1372a 1378a 1383a 1391a 1392a 1393a 1394a 1396a 1397a 1401a 1402a 1403a 1407a 1411a 1412a 1414a 1415a 1416a 1418a 1420a 1429a 1435a 1444a 1446a 1457a 1458a 1465a 1468a 1472a 1480a 1484a 1492a 1495a 1499a 1504a 1509a 1510a 1512a 1513a 1514a 1519a 1529a 1530a 1532a 1537a 1541a 1542a 1545a 1559a 1562a 1580a 1583a 1586a 1587a 1591a 1593a 1594a 1595a 1596a 1597a 1598a 8461a 8473a 8505a 8507a 8509a 8515a 8517a 8519a 8524a 8527a 8538a 8543a 8544a 8545a 8548a 8549a 8550a 8555a 8561a 8567a 8570a 8572a 8589a 8590a 8591a 10003a 10004a'''.split())
NOF|=PRINT
FO={}   # тот же рисунок, но снимок хуже: границы фона берём с хорошего снимка, совмещая картинки
for q,l in {'10082b':'10079b 10080b 10083b 10078b','10086b':'10085b 10087b','10091b':'10093b','10054b':'10055b 10057b 10061b 10063b 10067b 10070b 10059b 10065b 10071b 10073b',
  '1359b':'1341b','1357b+1371b':'1343b 1357b 1371b','1373b':'1345b 1364b','1372b+1587b':'1344b 1358b 1363b 1372b','1279b':'1278b 1282b','1284b':'1285b','1307b':'1301b 1303b 1310b','1298b':'1309b','1308b':'1312b','1349b':'1361b','1387b':'1391b 1395b','1385b':'1392b 1393b 1394b','1352b':'1366b 1370b','1431b':'1430b 1432b','1438b':'1439b','1443b':'1441b','1337b':'1336b','1406b':'1403b','1376b':'1365b','1314b':'1313b','1508b':'1511b 1524b','1528b':'1530b','1518b':'1519b 1520b 1532b','1533b':'1543b','8440b':'1590b 1591b','1553b':'1541b','1494b':'1495b',
  '585b':'584b','1173b+1181b':'1173b 1181b','1176b+1184b':'1176b 1184b','1175b':'1183b','1168b':'1166b','1169b':'1167b','1205b':'1206b','1208b':'1207b','1188b':'1186b','1193b':'1189b','1194b':'1190b','749b+750b+751b':'749b 750b 751b',
  '1132a':'1122a 1123a 1124a 1125a 1126a 1127a 1130a 1131a 1133a','1165a':'1138a 1139a 1144a 1145a 1152a 1153a 1155a 1156a 1157a 1158a 1159a 1160a 1161a 1162a 1163a 1164a 1166a 1167a','1174a':'1179a','1228a':'1198a 1199a 1206a 1207a 1229a 1227a','1188a':'1186a','1195a':'1191a','1250a':'1249a','1192a':'1196a','765a':'764a','767a':'766a','769a':'768a','789a':'790a 791a','781a':'782a 783a 784a 785a 786a 787a',
  '4513a':'4507a 4509a','6262a':'6263a','6236b':'6238b','6274b':'6273b','4789b':'4790b',
  '1035b':'1034b 1055b','1018b':'1054b','1640b':'1641b','1713b':'1712b','1715b':'1714b','1711b':'1710b','1656b':'1657b','1658b':'1659b','1654b':'1655b','1645b':'1646b','1647b':'1648b','1649b':'1650b','2094b':'2095b','2096b':'2097b','2061b':'2062b','2063b':'2064b','2100b':'2101b','1643b':'1644b',
  '2116b':'2117b','2123b':'2124b','2125b':'2126b','2127b':'2128b','2129b':'2130b','2135b':'2136b','2137b':'2138b','2139b':'2140b','2142b':'2143b','2144b':'2145b','2152b':'2153b','2157b':'2158b','2161b':'2162b','2166b':'2167b','2170b':'2171b','2174b':'2175b','2176b':'2177b',
  '2211b':'2212b','2244b':'2245b','2261b':'2260b','2320b+2370b':'2277b 2320b 2370b 2423b 2427b 2487b 2488b 2726b 2908b 2933b 2934b 3080b 3109b 3175b 3176b 3196b 3197b 3251b 3252b 3316b 3331b 3332b 3333b 3342b 3360b 3361b 3386b 3411b 3418b 3419b 3420b 3448b 3461b 3462b 3507b 3510b 3511b 3514b 3515b 3550b 3551b 3556b 3564b 3565b 3599b 3600b 3601b 3602b',
  '2619b':'2713b','2738b':'2783b','2813b':'2812b','2875b':'2876b','2929b':'2930b','2950b':'2951b','2983b':'2984b','2985b':'2986b','2989b':'2990b','2991b':'2992b','2993b':'2994b','2995b':'2996b','2997b':'2998b','3047b':'3048b','3053b':'3054b','3079b':'3078b','3072b':'3103b 3104b','3085b':'3086b','3850a':'3851a','3853a':'3854a','3856a':'3857a','3859a':'3860a','3862a':'3863a','3867a':'3868a','3872a':'3873a','3876a':'3877a','3881a':'3882a','3886a':'3887a','3896a':'3897a','3903a':'3904a','3850b':'3851b','3853b':'3854b','3872b':'3873b','3876b':'3877b','3881b':'3882b','3886b':'3887b','3896b':'3897b','3903b':'3904b','3945b':'3946b','3949b':'3950b','3999a':'3966a 3972a 4003a 4157a 4183a','4025a':'3967a 4000a 4158a 4184a','4256a':'4307a 4333a','8261b':'8260b','8263b':'8262b','8265b':'8264b','8267b':'8266b','8269b':'8268b','8271b':'8270b','8273b':'8272b','8275b':'8274b','8277b':'8276b','5553a':'5552a','4221a':'4220a 4222a 4223a 4224a 4225a 4226a','3968a':'4026a 4047a','4029a':'4030a 4031a 4032a 4033a 4034a 4035a 4036a','3147a':'3111a 3113a 3211a 3217a 3229a 3241a 3255a 3288a 3299a 3329a 3350a 3380a 3388a 3393a 3437a 3451a 3456a 3464a 3493a 3536a 3585a','3097a':'3072a 3073a 3078a 3079a 3175a 3176a 3196a 3197a 3200a 3222a 3223a 3236a 3237a 3242a 3243a 3244a 3245a 3246a 3247a 3248a 3249a 3250a 3251a 3252a 3257a 3258a 3259a 3260a 3261a 3264a 3265a 3266a 3267a 3268a 3274a 3275a 3303a 3312a 3313a 3316a 3331a 3332a 3333a 3342a 3360a 3361a 3386a 3411a 3412a 3418a 3419a 3420a 3448a 3461a 3462a 3507a 3510a 3511a 3514a 3515a 3541a 3550a 3551a 3556a 3602a 3564a 3565a 3588a 3589a 3590a 3591a 3592a 3599a 3601a 3605a 3606a','2892a':'2866a 2867a 2868a 2882a 2883a 2884a 2890a 2891a 2893a 2900a 2901a 2902a 2903a 2904a 2905a 2906a 2907a','2391b':'2392b','2168b':'2169b'}.items():
    for k in l.split(): FO[k]=q
CL={'1373b':(90,0,338,78),'1372b':(290,444,382,486)}
DF={k:v for v,l in {.22:'673a 721a 741a 1132a 1134a 1135a 1136a 1137a 1228a',.3:'1131b 1168b 1169b 1192a 1165a',.36:'1146b 1147b 1148b 1149b 1150b 1151b'}.items() for k in l.split()}   # тёмное зеркальное поле с крапинками: фон — всё, что темнее порога
ZD=set('4563b 4570b 4571b 4573b 4578b 4580b 4583b 4584b 4585b 4587b 4589b 4596b'.split())   # цветное небо под фигурой: нарисованные звёзды — не рельеф
DF.update({k:0 for k in '''1626a 1635a 1656a 1702a 1775a 1783a 1856a 2017a 2024a 2030a 2018a 2020a 2027a 2040a 2021a 2028a 2029a 2033a 2032a 2034a 2035a 2036a 2045a 2053a 2059a 2067a 2046a 2061a 2063a 2085a 2089a 2094a 2096a 2050a 2068a 2098a 2099a 2100a 2108a 2109a 2110a 2061b 2089b 2094b 2096b 1725b 966b 967b 1069b 1634b 1635b 1661b 1662b 1669b 1670b 1690b 1691b 1692b 1693b 1695b 1713b 1742b 1744b 1793b 1794b 1795b 1807b 1821b 1825b 1838b 1870b 1872b 1876b 1877b 1883b 1884b 1927b 1946b 1969b 1972b 1978b 1997b 2007b 2017b 2018b 2023b 2024b 2028b 2029b 2048b 2052b 2058b 2063b 2098b 2048a 2049a 2052a 2058a 2066a 2077a'''.split()})   # 0 — порог берём из самого снимка
DF.update({k:0 for k in '''2111a 2112a 2113a 2114a 2115a 2116a 2123a 2125a 2127a 2135a 2154a 2155a 2118a 2119a 2121a 2129a 2131a 2132a 2137a 2139a 2141a 2144a 2152a 2122a 2130a 2138a 2140a 2145a 2153a 2133a 2142a 2156a 2157a 2163a 2166a 2168a 2172a 2174a 2179a 2180a 2200a 2203a 2159a 2161a 2170a 2176a 2189a 2175a 2181a 2183a 2196a 2201a 2288a 2325a 2329a 2333a 2354a 2374a 2381a 2388a 2447a 2477a 2505a 2506a 2522a 2523a 2524a 2491a 2503a 2509a 2518a 2544a 2119b 2121b 2152b 2180b 2181b 2484b 2510b 2447b 2512b 2566b 2116b 2123b 2125b 2127b 2129b 2135b 2137b 2139b 2142b 2144b 2157b 2155b 2170b 2174b 2178b 2189b 2209b 2215b 2319b 2325b 2360b 2363b 2367b 2369b 2380b 2403b 2404b 2409b 2419b 2421b 2429b 2430b 2437b 2446b 2460b 2471b 2472b 2474b 2480b 2481b 2482b 2485b 2486b 2492b 2509b 2514b 2516b 2526b 2534b 2539b 2543b 2552b 2553b 2556b 2581b 2604b'''.split()})
FL=set('2277b 2320b 2370b 2423b 2427b 2487b 2488b 2726b 2908b 2933b 2934b 3080b 3109b 2846b 2847b 3175b 3176b 3196b 3197b 3251b 3252b 3316b 3331b 3332b 3333b 3342b 3360b 3361b 3386b 3411b 3418b 3419b 3420b 3448b 3461b 3462b 3507b 3510b 3511b 3514b 3515b 3550b 3551b 3556b 3564b 3565b 3599b 3600b 3601b 3602b'.split())   # мелкие острова посреди поля — шум снимка
FP={'2320b':['54,389 101,275 177,177 275,101 305,90 318,135 330,160 340,175 260,215 215,290 180,330 150,400 60,420','45,560 54,635 101,749 177,847 222,884 230,850 200,805 212,740 222,680 212,655 130,615','278,638 322,614 312,678 268,728 252,785 243,776 264,700','45,395 95,395 112,470 114,560 145,632 56,642 38,512','455,695 500,642 560,642 640,667 640,690 608,680 560,696 525,730 450,735'],'3296b':['167,651 148,587 140,520 145,453 162,387 190,326 229,271 277,224 333,186 395,159 460,144 455,150 455,640 380,650 235,712','857,651 876,587 884,520 879,453 862,387 834,326 795,271 747,224 691,186 629,159 564,144 569,150 569,640 644,650 789,712','816,850 807,858 797,867 787,874 777,882 766,889 756,896 745,903 734,909 723,915 711,921 683,863 693,858 702,852 712,847 721,841 730,835 739,829 748,823 756,816 765,809 773,802','313,921 301,915 290,909 279,903 268,896 258,889 247,882 237,874 227,867 217,858 208,850 251,802 259,809 268,816 276,823 285,829 294,835 303,841 312,847 322,852 331,858 341,863'],'3183b':['860,825 803,879 737,922 666,954 590,973 512,980 434,973 358,954 287,922 221,879 164,825 215,780 264,825 319,863 380,890 445,906 512,912 579,906 644,890 705,863 760,825 809,780','746,917 702,940 657,957 609,970 561,977 512,980 463,977 415,970 367,957 322,940 278,917 323,839 358,857 395,871 433,882 472,888 512,890 552,888 591,882 629,871 666,857 701,839'],'4404b':['986,512 983,562 976,611 963,658 945,705 922,749 895,791 864,829 829,864 791,895 749,922 705,945 658,963 611,976 562,983 512,986 462,983 413,976 366,963 319,945 275,922 233,895 195,864 160,829 129,791 102,749 79,705 61,658 48,611 41,562 38,512 41,462 48,413 61,366 79,319 102,275 129,233 160,195 195,160 233,129 275,102 319,79 366,61 413,48 462,41 512,38 562,41 611,48 658,61 705,79 749,102 791,129 829,160 864,195 895,233 922,275 945,319 963,366 976,413 983,462 986,512 558,512 558,507 557,502 556,498 554,493 552,489 549,485 546,481 543,478 539,475 535,472 531,470 526,468 522,467 517,466 512,466 507,466 502,467 498,468 493,470 489,472 485,475 481,478 478,481 475,485 472,489 470,493 468,498 467,502 466,507 466,512 466,517 467,522 468,526 470,531 472,535 475,539 478,543 481,546 485,549 489,552 493,554 498,556 502,557 507,558 512,558 517,558 522,557 526,556 531,554 535,552 539,549 543,546 546,543 549,539 552,535 554,531 556,526 557,522 558,517 558,512'],'4405b':['986,512 983,562 976,611 963,658 945,705 922,749 895,791 864,829 829,864 791,895 749,922 705,945 658,963 611,976 562,983 512,986 462,983 413,976 366,963 319,945 275,922 233,895 195,864 160,829 129,791 102,749 79,705 61,658 48,611 41,562 38,512 41,462 48,413 61,366 79,319 102,275 129,233 160,195 195,160 233,129 275,102 319,79 366,61 413,48 462,41 512,38 562,41 611,48 658,61 705,79 749,102 791,129 829,160 864,195 895,233 922,275 945,319 963,366 976,413 983,462 986,512 558,512 558,507 557,502 556,498 554,493 552,489 549,485 546,481 543,478 539,475 535,472 531,470 526,468 522,467 517,466 512,466 507,466 502,467 498,468 493,470 489,472 485,475 481,478 478,481 475,485 472,489 470,493 468,498 467,502 466,507 466,512 466,517 467,522 468,526 470,531 472,535 475,539 478,543 481,546 485,549 489,552 493,554 498,556 502,557 507,558 512,558 517,558 522,557 526,556 531,554 535,552 539,549 543,546 546,543 549,539 552,535 554,531 556,526 557,522 558,517 558,512'],'3949b':['694,400 806,400 802,478 790,490 790,538 694,538'],'2812b':['222,850 802,850 802,978 222,978'],'2677b':['735,93 770,114 804,138 835,165 864,195 891,227 914,261 934,297 951,334 857,373 843,343 827,315 809,288 788,263 766,240 741,219 715,200 687,184'],'2679b':['658,61 707,80 753,104 796,132 835,165 871,203 903,244 930,288 951,334 869,368 851,330 829,294 804,261 775,230 742,204 707,180 670,161 631,146'],'2683b':['643,56 686,71 727,90 767,112 804,138 838,168 870,201 898,237 922,275 834,326 815,296 793,268 768,242 741,219 712,198 681,181 648,166 615,154'],'2658b':['125,400 215,360 240,480 215,640 150,640 118,512']}   # поле, дорисованное по снимку (координаты 1024)
def fpoly(F,k):
    m=F.astype(np.uint8)
    for q in FP[k]: cv2.fillPoly(m,[np.array([[int(int(v)/2) for v in t.split(',')] for t in q.split()])],1)
    return m>0
def clr(F): F=ni.binary_closing(F,iterations=2);l,_=ni.label(~F);return F|(np.bincount(l.ravel())[l]<700)
DF.update({k:0 for k in '''2871b 2878b 2770b 2819b 2834b 2875b 2929b 2940b 3107b 2703a 2727a 2729a 2737a 2750a 2761a 2739a 2740a 2741a 2742a'''.split()})
DF.update({k:0 for k in '''2624b 2703b 2704b 2720b 2721b 2722b 2725b 2747b 2808b 2809b 2820b 2861b 2895b 2896b 2897b 2946b 2953b 3022b 3056b 3065b 3081b 3082b 3090b 3096b'''.split()})
DF.update({k:0 for k in '''3124b 3125b 3145b 3158b 3174b 3208b 3228b 3233b 3254b 3271b 3283b 3284b 3310b 3338b 3340b 3401b 3407b 3410b 3433b 3452b 3459b 3487b 3490b 3504b 3506b 3554b 3558b 3566b 3567b 3598b'''.split()})
DF.update({'3888b':0,'3889b':0});DO=set('5646b 5647b 4480a 4481a 3888b 3889b 4209b 4210b 4239b 4240b 4321b 4322b 4336b 4337b'.split());DF.update({k:0 for k in DO});DF.update({k:.06 for k in '4239b 4240b 4336b 4337b'.split()});DF.update({k:0 for k in '9114b 9746a 5752a 4196b 4186a 4187a 4260a 4261a 4282a 4283a'.split()})   # поле — только тёмная часть, светлый ободок выше
OS={f'{i}a' for i in (3851,3854,3857,3860,3863,3868,3873,3877,3882,3887,3897,3904)}   # номинал внизу свой, а не у донора поля
FA={'3949b':'680,470 700,330 735,235 850,195 905,240 950,330 975,430 980,540 962,650 930,735 895,790 868,770 892,722 862,690 848,640 846,520 845,490 825,478 820,436 806,436 802,478 790,490 790,538 690,538'}   # блик на поле: внутри контура поле всё, кроме чётких букв
def farea(F,L,k):
    m=np.zeros((512,512),np.uint8);cv2.fillPoly(m,[np.array([[int(int(v)/2) for v in t.split(',')] for t in FA[k].split()])],1)
    b=ni.binary_closing(np.abs(G(L,.7)-G(L,11))>.075,iterations=2)&(m>0);b=ni.binary_fill_holes(b);l,_=ni.label(b);n=np.bincount(l.ravel())[l];b&=(n>40)&(n<2500);return F|((m>0)&~b)
EG='512,470 545,500 640,518 780,528 880,550 950,580 992,608 1010,700 900,960 512,1030 270,960 285,840 320,755 380,680 430,610 460,560 480,520'
CN='512,468 562,500 596,560 636,580 690,636 735,690 885,858 830,960 700,1010 450,1026 414,1004 430,870 445,750 450,680 462,620 460,560 474,530'
TH={'4402a':(EG,436,124,72),'4403a':(EG,436,124,72),'4404a':(CN,458,122,78),'4405a':(CN,458,122,78)};TH.update({f'{i}a':None for i in (4186,4187,4260,4261,4282,4283)});TH.update({'4433a':.42,'4434a':.42})
def topf(F,L,k):   # поле с сильным плавным переходом яркости: буквы ищем по местному контрасту
    g=G(L,.7).astype(np.float32);q=(g-G(cv2.morphologyEx(g,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(33,33) if TH[k] is None or type(TH[k]) is float else (15,15))),1.5))<.075
    if TH[k] is None: return F|(q&(RR0>.79))
    if type(TH[k]) is float: return ni.binary_closing(F|(q&(RR0>.6)&(g<TH[k])),iterations=1)
    a,x,y,r=TH[k];m=np.zeros((512,512),np.uint8);cv2.fillPoly(m,[np.array([[int(int(v)/2) for v in t.split(',')] for t in a.split()])],1);cv2.circle(m,(x//2,y//2),r//2,1,-1)
    q&=m==0;l,_=ni.label(q);return q&(np.bincount(l.ravel())[l]>60)
BX={'4158a':(359,428,390,454),'4184a':(359,428,390,454),'4307a':(438,370,458,391),'4333a':(438,370,458,391)}   # другая последняя цифра года, чем на снимке-образце: берём её со своего снимка
def ownx(F,L,k):
    x0,y0,x1,y1=BX[k];F[y1:y1+9,x0:x1]=True;q=(G(L,.6)[y0:y1,x0:x1]*255).astype(np.uint8);F[y0:y1,x0:x1]=q<cv2.threshold(q,0,1,cv2.THRESH_OTSU)[0];return F
UF={'9505b':'330,640 430,600 560,500 760,500 900,600 960,760 860,920 640,1000 400,930 300,800','9481b':'250,300 330,130 480,90 620,160 660,330 640,560 600,720 800,960 512,1010 230,960 60,800 330,680 250,480','9429b':'30,760 130,680 330,740 460,980 30,980','9321b':'400,440 640,400 780,560 760,960 300,960 280,640','9276b':'60,990 400,740 620,880 740,740 990,660 990,990','9525b':'40,600 280,560 640,560 800,900 500,1000 200,900','9271b':'150,800 420,570 640,800 620,980 420,960','9264b':'280,175 413,143 636,159 716,286 693,477 604,636 684,763 763,922 509,992 223,922 64,763 48,604 254,556 270,413','9280b':'302,286 413,207 636,207 738,302 738,604 779,684 852,747 852,865 197,865 210,747 318,652 302,477','9291b':'207,190 350,121 525,121 620,238 620,540 190,540','9334b':'445,95 747,143 716,286 833,366 938,540 922,636 509,763 375,795 375,382 461,270','7237b':'302,382 588,350 600,510 572,668 660,985 480,1000 200,900 60,690 302,588 270,477','7751b':'480,560 800,640 800,860 700,960 480,940',**{k:'270,690 600,690 600,770 270,770' for k in ('8264b','8265b')},**{k:'470,640 725,640 725,800 470,800' for k in ('8268b','8269b')},'8267b':'540,140 566,140 745,385 745,800 255,715 255,585 385,500 385,385','5553a':'424,392 440,384 560,384 572,412 580,690 418,692'}   # гладкая деталь рисунка, а не поле (платье)
GG={f'{i}{s}' for i in range(4872,10003) for s in 'ab'}-set('4914b 5048b 5088b 5063a 5300a 5301a 5315a 5347a 5120a 5284b 5512b 5569b 5570b 5680b 5765b 5625b 5654b 5552a 5881a'.split())   # зеркальное поле с сильным переходом от чёрного к белому: фон — все большие гладкие участки, яркость не важна
def grad(L,Dl,Dlow,inn,F0,sd):
    g=G(L,.8);gx=cv2.Sobel(g,5,1,0)/8;gy=cv2.Sobel(g,5,0,1)/8;m=np.hypot(gx,gy)
    # переход яркости плавный: градиент почти не меняется по соседству; у рельефа он скачет
    v=np.sqrt(np.maximum(G(gx*gx+gy*gy,2.)-G(gx,2.)**2-G(gy,2.)**2,0))
    q=(m<.035)&(v<.0052)&inn;q=ni.binary_opening(q,iterations=2);l,_=ni.label(q);n=np.bincount(l.ravel());h=ni.mean(Dl-Dlow,l,np.arange(len(n)));u=ni.mean(v,l,np.arange(len(n)))*1e3;t=((n>420)&(h<.30)&(u<2.8))|((n>4500)&(h<.52)&(u<2.2))|((n>20000)&(h<.8)&(u<1.6));t[0]=False   # u — матовость: у рельефа она выше, чем у зеркала
    F=(ni.binary_dilation(t[l],iterations=2)&(m<.06)&inn)|F0
    for _ in range(5):   # заходим между буквами: яркость сравниваем с ближайшим уже найденным фоном
        w=F.astype(np.float32);gw=G(w,7)+1e-4;q=(gw>.06)&(np.abs(L-G(L*w,7)/gw)<.05)&(sd<.06)&(Dl-Dlow<.4)&inn;q=ni.binary_opening(q|F,iterations=1);l,_=ni.label(q|F);n=np.unique(l[F]);F=np.isin(l,n[n>0])&(q|F)
    # поле не обрывается посреди ровного места: дотягиваем по таким же гладким соседям
    q=ni.binary_opening((G(v,2.5)<.0030)&(m<.045)&(sd<.035)&inn,iterations=2);l,_=ni.label(q|F);k=np.bincount(l.ravel());c=np.bincount(l.ravel(),F.ravel());a=(c>.12*k)&(c>300);a[0]=False;F|=a[l]&q
    F=ni.binary_closing(F,iterations=2)&inn;l,_=ni.label(~F);F|=(np.bincount(l.ravel())[l]<70)&inn;l,_=ni.label(F);return F&(np.bincount(l.ravel())[l]>60)
NW=range(5898,10003)   # с этих монет включены две проверки ниже
def fdark(dk,RR):   # тёмное зеркало вокруг всего рисунка: поле и так найдено точно, доращивать нечего
    a=(RR>.68)&(RR<.90);t=((np.arctan2(yy-255.5,xx-255.5)+np.pi)*18/np.pi).astype(int)%36;n=np.bincount(t[a],minlength=36);d=np.bincount(t[a&dk],minlength=36);return (d>.25*n).sum()>=25
def deep(F,Dl,RR,inn):   # гладкий мундир или щека выше внешнего поля — это рельеф, а не поле
    l,n=ni.label(F);a=np.bincount(l.ravel(),minlength=n+1);a[0]=0;mx=ni.maximum(RR,l,np.arange(n+1));m=(mx>.74)&(a>300);M=m[l]
    if M.sum()<.12*inn.sum(): return F
    y,x=np.nonzero(M);A=np.c_[np.ones(len(x)),x/512,y/512];p=np.linalg.lstsq(A,Dl[M],rcond=None)[0];lo,hi=np.percentile(Dl[M],[5,90]);e=Dl-np.clip(p[0]+p[1]*xx/512+p[2]*yy/512,lo,hi)
    F=F.copy()
    for c in range(1,n+1):
        if not m[c] and a[c]>900 and np.median(e[l==c])>.15: F[l==c]=False
    q=ni.binary_opening(M&(e>.27),iterations=5);q=ni.binary_dilation(q,iterations=6)&M&(e>.18);lb,_=ni.label(q);F[np.bincount(lb.ravel())[lb]*(lb>0)>700]=False;return F
SK={f'{i}b' for i in (*range(4286,4292),*range(4308,4313),*range(4375,4381),*range(4420,4426))}-set('4289b 4312b 4420b 4422b 4425b'.split())   # небо над зданием с плавным переходом яркости — тоже поле
def ownb(F,L,inn):
    an=np.degrees(np.arctan2(yy-255.5,xx-255.5));z=(RR0>.765)&(RR0<.93)&(an>32)&(an<153)&inn;b=z&(an>49)&(an<131);g=G(L,1)
    t=cv2.threshold((np.clip(g[b],0,1)*255).astype(np.uint8),0,1,cv2.THRESH_OTSU)[0]/255*.9;F=F.copy();F[z]=True;q=ni.binary_opening(b&(g>t),iterations=1);l,_=ni.label(q);F[q&(np.bincount(l.ravel())[l]>60)]=False;return F
DF.update({f'{i}a':.375 for i in (2739,2740,2741,2742)})
GR=set('''4287b 4286b 4289b 4288b 4290b 4291b 4467b 4376b 4466b 4220b 4226b 4225b 4375b 4423b 4312b 4468b 4469b 4465b 4223b 4224b 3464b 3183b 3195b 3296b 2648b 2883b 3072a 3073a 3078a 3079a 2658b 2674b 2675b 2676b 2677b 2678b 2679b 2680b 2682b 2683b 2684b 2685b 2686b 2687b 2688b 2689b 2867b 2868b 2882b 2884b 2893b 2900b 2901b 2902b 2904b 2907b 2938b 3089b'''.split())   # гладкий фон с переходом света: доращиваем до рисунка
def warpF(i,s,im):   # источников может быть несколько («+»): фон — объединение, так пропадают чужие блики
    e=lambda m:(lambda g:G(np.hypot(cv2.Sobel(g,5,1,0),cv2.Sobel(g,5,0,1)),3))(G(cv2.cvtColor(m,6).astype(np.float32)/255,1.5));A=e(im);A/=A.std();U=np.zeros((512,512),bool);key=f'{i}{s}'
    for src in FO[key].split('+'):
        j,z=int(src[:-1]),src[-1];q=FO.pop(src,None);F=build(j,z)[1].astype(np.float32)
        if q: FO[src]=q
        if src!=key:
            B=e(ld(j,z)[0]);B/=B.std();c=-1
            for a in (0,-4,4,-8,8):   # монета могла лежать чуть повёрнутой
                t=np.radians(a);R=np.float32([[np.cos(t),-np.sin(t),256-256*np.cos(t)+256*np.sin(t)],[np.sin(t),np.cos(t),256-256*np.sin(t)-256*np.cos(t)]])
                try: c1,M1=cv2.findTransformECC(A,B,R,cv2.MOTION_AFFINE,(3,120,1e-5),(RR0<.93).astype(np.uint8),5)
                except cv2.error: continue
                if c1>c: c,M=c1,M1
                if c>.6: break
            print(key,'<-',src,'совпадение',round(c,3),flush=True)
            if c<.42: continue
            F=cv2.warpAffine(F,M,(512,512),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
        U|=F>.5
    return U
def build(i,s,dbg=False):
    im,al=ld(i,s);RR=ring(i,al);mk=(al>128)&(RR<.985);inn=RR<.93;L=cv2.cvtColor(im,6).astype(np.float32)/255
    lab=cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_BGR2LAB);ch=G(np.hypot(lab[...,1],lab[...,2]),1.2)
    # ---- фон: гладкий, большой, на глубине не выше окружения ----
    c=f'cache/{i}{s}.npy';D=np.load(c).astype(np.float32) if os.path.exists(c) else dep(im);np.save(c,D)
    lo,hi=np.percentile(D[inn],[2,98]);D=(D-lo)/(hi-lo)
    # ложная «чаша»: глубина растёт к краю одинаково со всех сторон — у плоской монеты так не бывает
    ri=np.clip((RR*64).astype(int),0,63);pr=[np.percentile(D[ri==k],35) if (ri==k).sum()>8 else None for k in range(63)];f0=next(v for v in pr if v is not None);q=f0;pr=[(q:=v if v is not None else q) for v in pr];pr=np.array(pr+[0]);pr[63]=pr[62];pr[:12]=np.median(pr[:12]);pr=ni.gaussian_filter1d(pr,2.5);rise=pr-np.minimum.accumulate(pr);D=D-np.interp(RR*64-.5,np.arange(64),rise).astype(np.float32)
    m=G(L,2.2);sd=np.sqrt(np.maximum(G(L*L,2.2)-m*m,0));gr=np.hypot(cv2.Sobel(G(L,1),5,1,0),cv2.Sobel(G(L,1),5,0,1))/8
    sm=(sd<.032)&(gr<.012)&inn;lb,n=ni.label(ni.binary_opening(sm,iterations=2));F=np.zeros_like(sm)
    ar=np.bincount(lb.ravel());Dl=G(D,1);Dlow=ni.percentile_filter(cv2.resize(Dl,(128,128)),20,size=45);Dlow=cv2.resize(Dlow.astype(np.float32),(512,512))
    # главный фон — самый большой гладкий участок, лежащий ниже окружения; остальное должно совпасть с ним по яркости и глубине
    o=[k for k in np.argsort(-ar[1:])[:40]+1 if ar[k]>700 and np.median((Dl-Dlow)[lb==k])<.16]
    if o:
        o.sort(key=lambda k:-ar[k]*(1.3-np.median(Dl[lb==k])));q=lb==o[0];v0=np.median(L[q]);yq,xq=np.nonzero(q);A=np.c_[np.ones(len(xq)),xq/512,yq/512]
        p=np.linalg.lstsq(A,Dl[q],rcond=None)[0];pl=np.clip(p[0]+p[1]*xx/512+p[2]*yy/512,Dl[q].min(),Dl[q].max());ok=lambda q,tl:abs(np.median(L[q])-v0)<tl and np.median((Dl-pl)[q])<.15
        for k in o:
            q=lb==k
            if ok(q,.13): F|=q
        lv=[v0]
        for k in o:   # поле с плавным переходом яркости: второй большой гладкий участок на той же глубине — тоже поле
            q=lb==k
            if ar[k]>1500 and .13<=abs(np.median(L[q])-v0)<.3 and abs(np.median((Dl-pl)[q]))<.12 and np.median(ch[q])<30: F|=q;lv.append(float(np.median(L[q])))
        near=np.min([np.abs(L-v) for v in lv],0)<.07;f2=near&(sd<.05)&inn&((Dl-pl)<.13)&((Dl-Dlow)<.16);l2,_=ni.label(f2);a2=np.bincount(l2.ravel());F|=(a2[l2]>25)&f2
        for _ in range(4 if s=='b' and i not in (82,85,86,88,91,218,223,249,293) else 0):   # доращиваем поле по соседям: глубина и яркость сравниваются с ближайшим уже найденным фоном
            w0=F.astype(np.float32);gw=G(w0,22)+1e-4;ok2=(gw>.03)&(np.abs(L-G(L*w0,22)/gw)<.05)&(Dl-G(Dl*w0,22)/gw<.08)&(sd<.03)&inn;l2,_=ni.label(ok2|F);F=(ok2&(np.isin(l2,np.unique(l2[F]))))|F
        F=ni.binary_closing(F,iterations=2)&inn;F=cv2.medianBlur(F.astype(np.uint8),5)>0;big=G(F.astype(np.float32),7);F&=~((big<.42)&(sd>.022))   # крапинки на матовой фактуре — не фон
        tx=G(((sd>.018)&(np.abs(m-v0)<.05)&(np.abs(L-v0)<.13)).astype(np.float32),13);F&=tx<.42   # матовая фактура вокруг — это не ровное поле
        l3,_=ni.label(F);F&=np.bincount(l3.ravel())[l3]>150
    if F.sum()<.07*inn.sum() or (o and np.min([np.abs(L[F]-v) for v in lv],0).std()>.06): F[:]=False   # уверенного фона нет — работаем только с деталями
    if f'{i}{s}' in NOF: F[:]=False
    if s=='a' and F.any() and F.sum()<.13*inn.sum() and np.hypot(xx[F].mean()-255.5,yy[F].mean()-255.5)>40: F[:]=False   # герб: поле найдено только с одного бока
    dk=(G(L,1)<.15)&inn
    if f'{i}{s}' not in NOF and dk.sum()>.13*inn.sum():   # чёрное зеркало пруфа — это всегда фон
        q=ni.binary_opening(dk,iterations=1);l3,_=ni.label(q);F=q&(np.bincount(l3.ravel())[l3]>30);pl=0;v0=.03;lv=[v0]
    if f'{i}{s}' in DO: F[:]=False
    if f'{i}{s}' in DF: th=DF[f'{i}{s}'] or cv2.threshold((np.clip(G(L,1.2)[RR0<.93],0,1)*255).astype(np.uint8),0,1,cv2.THRESH_OTSU)[0]/255*.86;q=ni.binary_opening(G(L,1.2)<th,iterations=1);l3,_=ni.label(q);F|=q&(np.bincount(l3.ravel())[l3]>400)&inn;l3,_=ni.label(~F);F|=(np.bincount(l3.ravel())[l3]<90)&inn;lv=[float(np.median(L[F]))]
    if f'{i}{s}' in ZD: v=im.astype(np.float32);mx=v.max(2);q=(((mx-v.min(2))/np.maximum(mx,1)>.3)|(mx<60))&(RR0<.705);q=ni.binary_closing(q,iterations=1);l4,_=ni.label(~q);q|=np.bincount(l4.ravel())[l4]<110;F|=q&(RR0<.705);lv=[float(np.median(L[F]))]
    if f'{i}{s}' in CL: x0,y0,x1,y1=CL[f'{i}{s}'];F[(xx>=x0)&(xx<x1)&(yy>=y0)&(yy<y1)&inn]=True   # надпись фотографа на поле — не рельеф
    if f'{i}{s}' in FP: F=fpoly(F,f'{i}{s}')&inn
    if f'{i}{s}' in FA: F=farea(F,L,f'{i}{s}')&inn
    if f'{i}{s}' in FO: F=warpF(i,s,im)&inn;lv=[float(np.median(L[F]))] if F.any() else [0.]
    if f'{i}{s}' in TH: F=topf(F,L,f'{i}{s}')&inn;lv=[float(np.median(L[F]))]
    if f'{i}{s}' in BX: F=ownx(F,L,f'{i}{s}')&inn
    if f'{i}{s}' in OS: F=ownb(F,L,inn)
    if f'{i}{s}' in FP: F=fpoly(F,f'{i}{s}')&inn
    if f'{i}{s}' in FL: F=clr(F)&inn
    if f'{i}{s}' in GR and F.any():
        q=ni.binary_opening((sd<.022)&(gr<.0095)&inn&(Dl-Dlow<.2),iterations=2);l5,_=ni.label(q|F);k=np.bincount(l5.ravel());t=np.zeros(len(k),bool);t[np.unique(l5[F])]=True;t[0]=False;t|=(k>900)&(np.bincount(l5.ravel(),RR0.ravel())/np.maximum(k,1)>.62);t[0]=False
        F=ni.binary_closing(F|(q&t[l5]),iterations=4)&inn;l5,_=ni.label(~F);F|=(np.bincount(l5.ravel())[l5]<500)&inn
    if f'{i}{s}' in GG and f'{i}{s}' not in NOF and f'{i}{s}' not in FO and not (i in NW and fdark(dk,RR)): f0=F.any();F=grad(L,Dl,Dlow,inn,F,sd);w1=F.astype(np.float32);lv=[G(L*w1,10)/(G(w1,10)+1e-3)] if F.any() else [0.]
    if f'{i}{s}' in GG and f'{i}{s}' not in NOF and f'{i}{s}' not in FO and not (i in NW and fdark(dk,RR)) and not f0 and F.sum()<.13*inn.sum(): F[:]=False   # нашёлся только клочок — лучше ровный лёгкий рельеф
    if f'{i}{s}' in UF: m0=np.zeros((512,512),np.uint8);cv2.fillPoly(m0,[np.array([[int(int(v)/2) for v in t.split(',')] for t in UF[f'{i}{s}'].split()])],1);F&=m0==0
    if s=='a' and 7780<=i<=8439 and F.any():   # ПМР: гладкое солнце внутри герба — не поле
        l6,_=ni.label(F);n6=np.bincount(l6.ravel());r6=ni.maximum(RR0,l6,np.arange(len(n6)));F&=~((n6<6000)&(r6<.62))[l6]
    if f'{i}{s}' in SK:
        q=ni.binary_opening((sd<.03)&(gr<.014)&(((RR0<.62)&(yy<190))|((yy>392)&inn)),iterations=1);l5,_=ni.label(q);F=ni.binary_closing(F|(q&(np.bincount(l5.ravel())[l5]>150)),iterations=4)&inn;l5,_=ni.label(~F);F|=(np.bincount(l5.ravel())[l5]<500)&inn
    if i in NW and F.any() and f'{i}{s}' not in FP and f'{i}{s}' not in FO: F=deep(F,Dl,RR,inn)
    # ---- крупная форма: сжимаем перепады глубины, как в чеканке ----
    gx=np.diff(D,axis=1,append=D[:,-1:]);gy=np.diff(D,axis=0,append=D[-1:]);g=np.hypot(gx,gy)+1e-9
    a=.012;k=np.minimum(1,(a/g)**.72)                      # крутые обрывы сплющиваются, плавные формы остаются
    k=k*np.clip((g-.0016)/.0022,0,1);Ff=G(F.astype(np.float32),1.5);k=k*(1-Ff);k[~inn]=0
    B=poisson(gx*k,gy*k);w=F&(RR<.9);
    if F.any():   # фон — нулевая плоскость: убираем плавный увод
        S=G(np.where(w,B,0).astype(np.float32),45)/(G(w.astype(np.float32),45)+1e-3);cf=np.clip(G(w.astype(np.float32),45)*6,0,1);B=B-(S*cf+(1-cf)*np.median(B[w]))
    else: B=(B-G(B.astype(np.float32),50))*.6;B=B-np.percentile(B[inn],5)
    B=np.maximum(B,0)*(1-Ff);pk=np.percentile(B[inn],99.5);B/=max(.45,pk) if F.any() else 1.;B*=1 if s=='b' else .3;B*=1-.6*np.clip((RR-.68)/.24,0,1)**1.5
    ch0=np.clip((ch-38)/25,0,1);hue=np.degrees(np.arctan2(lab[...,2],lab[...,1]));paint=G((ch0*(np.abs(hue-85)>32)).astype(np.float32),2.5);B*=1-.55*paint   # цветная печать: форму приглушаем
    # ---- края элементов: подняты над фоном независимо от того, светлее они или темнее ----
    d=cv2.distanceTransform(((~F)&mk).astype(np.uint8),cv2.DIST_L2,5);E=1-np.exp(-d/3.2);E=G(E.astype(np.float32),.8) if F.any() else np.ones_like(B)*.0
    if F.any(): c0=np.clip((np.min([np.abs(G(L,2.5)-v) for v in lv],0)-.02)/.05,0,1);c0=np.maximum(ni.grey_dilation(c0,size=5),np.clip(B/.06,0,1));E=E*G(c0.astype(np.float32),2)   # матовая фактура той же яркости, что фон, — не ступенька
    # ---- мелкие детали: светотень внутри рельефа, без фона и без цветных границ ----
    W=(1-Ff)*mk+1e-3;nb=lambda x,q:G(x*W,q)/G(W,q);l=np.log(L+.06);t=nb(l,.7)-nb(l,7);t=t/(np.sqrt(nb(t*t,22))+.10)
    cg=np.hypot(cv2.Sobel(ch,5,1,0),cv2.Sobel(ch,5,0,1))/8;
    t=np.tanh(t*.8)*(1-Ff)*np.exp(-(cg/7)**2)*(1-.75*paint)
    fade=np.clip((.945-RR)/.02,0,1);A=np.clip((.62*B+.20*E)*fade,0,1.02);T=(.05 if f'{i}{s}' in PRINT else .105 if F.any() else .17)*t*fade;A=A*0 if f'{i}{s}' in PRINT else A;H=fin(A+T)
    if dbg: return im,D,F,B,E,t,H
    return H,F,A,T
def fin(H): H=G(H.astype(np.float32),.6);return np.where(H<0,H*.4,H)
def tiles(A,T,out,q=88):   # компактно: сверху крупная форма, снизу детали; собирается в браузере
    from PIL import Image
    v=np.vstack([A*250,128+T*620]);Image.fromarray(np.clip(np.round(v),0,255).astype(np.uint8)).convert('RGB').save(out,quality=q,method=6)
def untile(f):
    from PIL import Image
    v=np.asarray(Image.open(f).convert('L')).astype(np.float32);return fin(G(v[:512]/250,1.)+(v[512:]-128)/620)
def pack(H,out,n=512):
    H=cv2.resize(H,(n,n),interpolation=cv2.INTER_CUBIC) if n!=512 else H;K=11.0*n/512   # наклон в единицах полумонеты
    q=lambda g:128+127*np.sign(g)*np.sqrt(np.clip(np.abs(g)/2.4,0,1))   # корень: у ровных мест точность выше
    gx=cv2.Sobel(H,5,1,0,ksize=3)/8*K;gy=-cv2.Sobel(H,5,0,1,ksize=3)/8*K
    cv2.imwrite(out,np.clip(np.round(np.dstack([np.clip(H/1.05+.04,0,1)*255,q(gy),q(gx)])),0,255).astype(np.uint8))
def clay(H,l=(-.45,.55,.7)):
    gx=cv2.Sobel(H,5,1,0)/8*11;gy=-cv2.Sobel(H,5,0,1)/8*11;n=np.dstack([-gx,-gy,np.ones_like(H)]);n/=np.linalg.norm(n,axis=2,keepdims=True);l=np.array(l)/np.linalg.norm(l);return np.clip(.12+.95*np.maximum(0,n@l),0,1)
if __name__=='__main__':   # python relief.py 27 25 … → out/ID{a,b}.webp и признак «есть ровное поле» (2) или нет (1)
    os.makedirs('out',exist_ok=True);os.makedirs('cache',exist_ok=True)
    for i in map(int,sys.argv[1:]):
        fl=[]
        for s in 'ab': H,F,A,T=build(i,s);tiles(A,T,f'out/{i}{s}.webp',90);fl.append(2 if F.any() else 1)
        print(i,fl)
