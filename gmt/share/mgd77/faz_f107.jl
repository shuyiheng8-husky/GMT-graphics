ftp://ftp.ngdc.noaa.gov/STP/space-weather/solar-data/solar-features/solar-radio/noontime-flux/penticton/penticton_absolute/listings/


a = [[1:31], [32:59], [60:90], [91:120], [121:151], [152:181], [182:212], [213:243], [244:273], [274:304], [305:334], [335:365]];

ab = [1:31], [32:60], [61:91], [92:121], [122:152], [153:182], [183:213], [214:244], [245:274], [275:305], [306:335], [336:366]];

T = [a,a,ab,a,a,a,ab]; 
T = [b, [365 .+ n for n in b], [365+366 .+ n for n in b], [2*365+366 .+ n for n in b], [3*365+366 .+ n for n in b], [4*365+366 .+ n for n in b], [4*365+2*366 .+ n for n in b]]

y = 2018:2024;
mo = 1:12;

for k=1:length(T), m=1:12; println(y[k], GMT.@sprintf(" %.02d %5.0f", m, 10*mean(f107[T[k][m],2]))); end

