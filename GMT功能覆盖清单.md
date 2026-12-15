# GMT 功能覆盖清单 · 全模块参数面板

- GMT：捆绑 6.7.0（D:\paper_bot\gmt_plot_gui\gmt）
- 模块数：158（gmt --show-modules）
- **每个模块均有独立参数面板**（左侧分类 → 右侧按 usage 解析的选项字段）
- 更新：2026-12-10（北京时间）
- 状态词仅允许：界面已接且实测跑通 / 界面已接但未实测 /（失败原因说明）

## 统计

| 状态 | 数量 |
|---|---|
| 界面已接且实测跑通 | 5 |
| 界面已接但未实测 | 153 |
| 参数面板已连接 | 158 / 158 |

**不声称每个模块都已用真实数据跑通。** 未实测模块仍有完整参数页。

## CPT 数量核对

- share/cpt 下 .cpt 文件总数（递归）= **232**（捆绑与 c:\programs\gmt6 相同）
- 顶层 98 + 子目录 134；**不重复 basename = 132**
- 重复 basename 98 个（顶层多为子目录副本）
- 非 .cpt 文件 = 0
- 此前 232 = 递归含副本；不是 125。125 接近去重量级/旧口径；本机 6.7.0 实测如上。

## 抽检

| 模块 | 结果 | 输出 |
|---|---|---|
| `grdimage` | 界面已接且实测跑通 | `output\spot_mod_grdimage.png` |
| `grdinfo` | 界面已接且实测跑通 | `output\spot_grdinfo.txt` |
| `grdcut` | 界面已接且实测跑通 | `output\spot_grdcut.nc` |
| `gmtinfo` | 界面已接且实测跑通 | `output\spot_gmtinfo.txt` |
| `earthtide` | 界面已接且实测跑通 | `output\spot_earthtide.txt` |
| 导出 PNG | 另存为 API | `export_test\spot_export.png` |

## 全表（158）

- `backtracker` — **界面已接但未实测** — Generate forward and backward flowlines and hotspot — 参数面板已生成；选项 21 个；缺样例时请自备输入
- `barb` — **界面已接但未实测** — Plot wind barbs in 2-D and 3-D — 参数面板已生成；选项 29 个；缺样例时请自备输入
- `basemap` — **界面已接但未实测** — Plot base maps and frames — 参数面板已生成；选项 15 个；缺样例时请自备输入
- `batch` — **界面已接但未实测** — Automate batch job processing — 参数面板已生成；选项 13 个；缺样例时请自备输入
- `begin` — **界面已接但未实测** — Initiate a new GMT modern mode session — 参数面板已生成；选项 2 个；缺样例时请自备输入
- `blockmean` — **界面已接但未实测** — Block average (x,y,z) data tables by mean estimation — 参数面板已生成；选项 20 个；缺样例时请自备输入
- `blockmedian` — **界面已接但未实测** — Block average (x,y,z) data tables by median — 参数面板已生成；选项 21 个；缺样例时请自备输入
- `blockmode` — **界面已接但未实测** — Block average (x,y,z) data tables by mode estimation — 参数面板已生成；选项 21 个；缺样例时请自备输入
- `clear` — **界面已接但未实测** — Delete current default settings, or the cache, data, — 参数面板已生成；选项 2 个；缺样例时请自备输入
- `clip` — **界面已接但未实测** — Initialize or terminate polygonal clip paths — 参数面板已生成；选项 23 个；缺样例时请自备输入
- `coast` — **界面已接但未实测** — Plot continents, countries, shorelines, rivers, and — 参数面板已生成；选项 27 个；缺样例时请自备输入
- `colorbar` — **界面已接但未实测** — Plot gray scale or color scale bar — 参数面板已生成；选项 23 个；缺样例时请自备输入
- `contour` — **界面已接但未实测** — Contour table data by direct triangulation — 参数面板已生成；选项 31 个；缺样例时请自备输入
- `coupe` — **界面已接但未实测** — Plot cross-sections of focal mechanisms — 参数面板已生成；选项 29 个；缺样例时请自备输入
- `dimfilter` — **界面已接但未实测** — Directional filtering of grids in the space domain — 参数面板已生成；选项 12 个；缺样例时请自备输入
- `docs` — **界面已接但未实测** — Show HTML documentation of specified module — 参数面板已生成；选项 4 个；缺样例时请自备输入
- `earthtide` — **界面已接且实测跑通** — Compute grids or time-series of solid Earth tides — 输出 output\spot_earthtide.txt；选项字段 12
- `end` — **界面已接但未实测** — Terminate GMT modern mode session and produce optional — 参数面板已生成；选项 1 个；缺样例时请自备输入
- `events` — **界面已接但未实测** — Plot event symbols, lines, polygons and labels for one — 参数面板已生成；选项 34 个；缺样例时请自备输入
- `figure` — **界面已接但未实测** — Set attributes for the current modern mode session figure — 参数面板已生成；选项 1 个；缺样例时请自备输入
- `filter1d` — **界面已接但未实测** — Time domain filtering of 1-D data tables — 参数面板已生成；选项 20 个；缺样例时请自备输入
- `fitcircle` — **界面已接但未实测** — Find mean position and great [or small] circle fit to — 参数面板已生成；选项 14 个；缺样例时请自备输入
- `fzanalyzer` — **界面已接但未实测** — Analysis of fracture zones using crossing profiles — 参数面板已生成；选项 11 个；缺样例时请自备输入
- `fzblender` — **界面已接但未实测** — Produce a smooth blended FZ trace — 参数面板已生成；选项 9 个；缺样例时请自备输入
- `gmt2kml` — **界面已接但未实测** — Convert GMT data table to Google Earth KML file — 参数面板已生成；选项 27 个；缺样例时请自备输入
- `gmtbinstats` — **界面已接但未实测** — Bin spatial data and determine statistics per bin — 参数面板已生成；选项 20 个；缺样例时请自备输入
- `gmtconnect` — **界面已接但未实测** — Connect individual lines whose end points match within — 参数面板已生成；选项 17 个；缺样例时请自备输入
- `gmtconvert` — **界面已接但未实测** — Convert, paste, or extract columns from data tables — 参数面板已生成；选项 26 个；缺样例时请自备输入
- `gmtdefaults` — **界面已接但未实测** — List current GMT default settings — 参数面板已生成；选项 2 个；缺样例时请自备输入
- `gmtflexure` — **界面已接但未实测** — Compute flexural deformation of 2-D loads, — 参数面板已生成；选项 19 个；缺样例时请自备输入
- `gmtget` — **界面已接但未实测** — Get individual GMT default settings or download data sets — 参数面板已生成；选项 7 个；缺样例时请自备输入
- `gmtgravmag3d` — **界面已接但未实测** — Compute the gravity/magnetic anomaly of a 3-D — 参数面板已生成；选项 20 个；缺样例时请自备输入
- `gmtinfo` — **界面已接且实测跑通** — Get information about data tables — 输出 output\spot_gmtinfo.txt；选项字段 23
- `gmtisf` — **界面已接但未实测** — Read seismicity data in the ISF formated file — 参数面板已生成；选项 4 个；缺样例时请自备输入
- `gmtlogo` — **界面已接但未实测** — Plot the GMT logo — 参数面板已生成；选项 13 个；缺样例时请自备输入
- `gmtmath` — **界面已接但未实测** — Reverse Polish Notation (RPN) calculator for data tables — 参数面板已生成；选项 21 个；缺样例时请自备输入
- `gmtpmodeler` — **界面已接但未实测** — Evaluate a plate motion model at given locations — 参数面板已生成；选项 16 个；缺样例时请自备输入
- `gmtregress` — **界面已接但未实测** — Linear regression of 1-D data sets — 参数面板已生成；选项 20 个；缺样例时请自备输入
- `gmtselect` — **界面已接但未实测** — Select data table subsets based on multiple spatial — 参数面板已生成；选项 26 个；缺样例时请自备输入
- `gmtset` — **界面已接但未实测** — Change individual GMT default settings — 参数面板已生成；选项 5 个；缺样例时请自备输入
- `gmtsimplify` — **界面已接但未实测** — Line reduction using the Douglas-Peucker algorithm — 参数面板已生成；选项 12 个；缺样例时请自备输入
- `gmtspatial` — **界面已接但未实测** — Geospatial operations on points, lines and polygons — 参数面板已生成；选项 26 个；缺样例时请自备输入
- `gmtsplit` — **界面已接但未实测** — Split xyz[dh] data tables into individual segments — 参数面板已生成；选项 17 个；缺样例时请自备输入
- `gmtvector` — **界面已接但未实测** — Operations on Cartesian vectors in 2-D and 3-D — 参数面板已生成；选项 17 个；缺样例时请自备输入
- `gmtwhich` — **界面已接但未实测** — Find full path to specified files — 参数面板已生成；选项 5 个；缺样例时请自备输入
- `gpsgridder` — **界面已接但未实测** — Interpolate GPS velocities using Green's functions — 参数面板已生成；选项 24 个；缺样例时请自备输入
- `gravfft` — **界面已接但未实测** — Spectral calculations of gravity, isostasy, — 参数面板已生成；选项 15 个；缺样例时请自备输入
- `gravprisms` — **界面已接但未实测** — Compute geopotential anomalies over 3-D vertical — 参数面板已生成；选项 25 个；缺样例时请自备输入
- `grd2cpt` — **界面已接但未实测** — Make linear or histogram-equalized color palette table — 参数面板已生成；选项 21 个；缺样例时请自备输入
- `grd2kml` — **界面已接但未实测** — Create KML image quadtree from single grid — 参数面板已生成；选项 14 个；缺样例时请自备输入
- `grd2xyz` — **界面已接但未实测** — Convert grid to data table — 参数面板已生成；选项 15 个；缺样例时请自备输入
- `grdbarb` — **界面已接但未实测** — Plot wind barb field from two component grids — 参数面板已生成；选项 22 个；缺样例时请自备输入
- `grdblend` — **界面已接但未实测** — Blend several partially overlapping grids into one larger — 参数面板已生成；选项 12 个；缺样例时请自备输入
- `grdclip` — **界面已接但未实测** — Clip the range of grid values — 参数面板已生成；选项 4 个；缺样例时请自备输入
- `grdcontour` — **界面已接但未实测** — Make contour map using a grid — 参数面板已生成；选项 29 个；缺样例时请自备输入
- `grdconvert` — **界面已接但未实测** — Convert between different grid formats — 参数面板已生成；选项 7 个；缺样例时请自备输入
- `grdcut` — **界面已接且实测跑通** — Extract subregion from a grid or image or a slice from a — 输出 output\spot_grdcut.nc；选项字段 12
- `grdedit` — **界面已接但未实测** — Modify header or content of a grid — 参数面板已生成；选项 19 个；缺样例时请自备输入
- `grdfft` — **界面已接但未实测** — Mathematical operations on grids in the spectral domain — 参数面板已生成；选项 14 个；缺样例时请自备输入
- `grdfill` — **界面已接但未实测** — Interpolate across holes in a grid — 参数面板已生成；选项 7 个；缺样例时请自备输入
- `grdfilter` — **界面已接但未实测** — Filter a grid in the space (or time) domain — 参数面板已生成；选项 11 个；缺样例时请自备输入
- `grdflexure` — **界面已接但未实测** — Compute flexural deformation of 3-D surfaces for — 参数面板已生成；选项 18 个；缺样例时请自备输入
- `grdgdal` — **界面已接但未实测** — Execute GDAL raster programs from GMT — 参数面板已生成；选项 15 个；缺样例时请自备输入
- `grdgradient` — **界面已接但未实测** — Compute directional gradients from a grid — 参数面板已生成；选项 11 个；缺样例时请自备输入
- `grdgravmag3d` — **界面已接但未实测** — Computes the gravity effect of one (or two) — 参数面板已生成；选项 15 个；缺样例时请自备输入
- `grdhisteq` — **界面已接但未实测** — Perform histogram equalization for a grid — 参数面板已生成；选项 8 个；缺样例时请自备输入
- `grdimage` — **界面已接且实测跑通** — Project and plot grids or images — 输出 output\spot_mod_grdimage.png；选项字段 25
- `grdinfo` — **界面已接且实测跑通** — Extract information from 2-D grids or 3-D cubes — 输出 output\spot_grdinfo.txt；选项字段 14
- `grdinterpolate` — **界面已接但未实测** — Interpolate a 3-D cube, 2-D grids or 1-D series — 参数面板已生成；选项 21 个；缺样例时请自备输入
- `grdlandmask` — **界面已接但未实测** — Create a "wet-dry" mask grid from shoreline data — 参数面板已生成；选项 10 个；缺样例时请自备输入
- `grdmask` — **界面已接但未实测** — Create mask grid from polygons or point coverage — 参数面板已生成；选项 21 个；缺样例时请自备输入
- `grdmath` — **界面已接但未实测** — Reverse Polish Notation (RPN) calculator for grids — 参数面板已生成；选项 19 个；缺样例时请自备输入
- `grdmix` — **界面已接但未实测** — Blending and transforming grids and images — 参数面板已生成；选项 12 个；缺样例时请自备输入
- `grdpaste` — **界面已接但未实测** — Join two grids along their common edge — 参数面板已生成；选项 4 个；缺样例时请自备输入
- `grdpmodeler` — **界面已接但未实测** — Evaluate a plate motion model on a geographic — 参数面板已生成；选项 13 个；缺样例时请自备输入
- `grdproject` — **界面已接但未实测** — Forward and inverse map transformation of grids — 参数面板已生成；选项 13 个；缺样例时请自备输入
- `grdredpol` — **界面已接但未实测** — Compute the Continuous Reduction To the Pole, AKA — 参数面板已生成；选项 12 个；缺样例时请自备输入
- `grdrotater` — **界面已接但未实测** — Finite rotation reconstruction of geographic grid — 参数面板已生成；选项 16 个；缺样例时请自备输入
- `grdsample` — **界面已接但未实测** — Resample a grid onto a new lattice — 参数面板已生成；选项 9 个；缺样例时请自备输入
- `grdseamount` — **界面已接但未实测** — Create synthetic seamounts (Gaussian, parabolic, — 参数面板已生成；选项 26 个；缺样例时请自备输入
- `grdselect` — **界面已接但未实测** — Make selections or determine common regions from 2-D — 参数面板已生成；选项 18 个；缺样例时请自备输入
- `grdshake` — **界面已接但未实测** — Compute Peak Ground Acceleration/Velocity and — 参数面板已生成；选项 10 个；缺样例时请自备输入
- `grdspotter` — **界面已接但未实测** — Create CVA grid from a gravity or topography grid — 参数面板已生成；选项 17 个；缺样例时请自备输入
- `grdtrack` — **界面已接但未实测** — Sample one or more grids at specified locations — 参数面板已生成；选项 26 个；缺样例时请自备输入
- `grdtrend` — **界面已接但未实测** — Fit trend surface to grids and compute residuals — 参数面板已生成；选项 6 个；缺样例时请自备输入
- `grdvector` — **界面已接但未实测** — Plot vector field from two component grids — 参数面板已生成；选项 24 个；缺样例时请自备输入
- `grdview` — **界面已接但未实测** — Create 3-D perspective image or surface mesh from a grid — 参数面板已生成；选项 22 个；缺样例时请自备输入
- `grdvolume` — **界面已接但未实测** — Calculate grid volume and area constrained by a — 参数面板已生成；选项 11 个；缺样例时请自备输入
- `grdvs30` — **界面已接但未实测** — Compute VS30 — 参数面板已生成；选项 7 个；缺样例时请自备输入
- `greenspline` — **界面已接但未实测** — Interpolate using Green's functions for splines in 1- — 参数面板已生成；选项 28 个；缺样例时请自备输入
- `gshhg` — **界面已接但未实测** — Extract data tables from binary GSHHG or WDBII data files — 面板已接；需要 GSHHG .b 二进制文件，本机 share 未找到 .b。
- `histogram` — **界面已接但未实测** — Calculate and plot histograms — 参数面板已生成；选项 35 个；缺样例时请自备输入
- `hotspotter` — **界面已接但未实测** — Create CVA grid from seamount locations — 参数面板已生成；选项 16 个；缺样例时请自备输入
- `image` — **界面已接但未实测** — Plot raster or EPS images — 参数面板已生成；选项 15 个；缺样例时请自备输入
- `img2grd` — **界面已接但未实测** — Extract a subset from an img file in Mercator or Geographic — 参数面板已生成；选项 13 个；缺样例时请自备输入
- `inset` — **界面已接但未实测** — Manage figure inset setup and completion — 参数面板已生成；选项 5 个；缺样例时请自备输入
- `kml2gmt` — **界面已接但未实测** — Extract GMT table data from Google Earth KML files — 参数面板已生成；选项 7 个；缺样例时请自备输入
- `legend` — **界面已接但未实测** — Plot a legend — 参数面板已生成；选项 16 个；缺样例时请自备输入
- `makecpt` — **界面已接但未实测** — Make GMT color palette tables — 参数面板已生成；选项 20 个；缺样例时请自备输入
- `mapproject` — **界面已接但未实测** — Forward and inverse map transformations, datum — 参数面板已生成；选项 29 个；缺样例时请自备输入
- `mask` — **界面已接但未实测** — Clip or mask map areas with no data table coverage — 参数面板已生成；选项 28 个；缺样例时请自备输入
- `meca` — **界面已接但未实测** — Plot focal mechanisms — 参数面板已生成；选项 28 个；缺样例时请自备输入
- `mgd77convert` — **界面已接但未实测** — Convert MGD77 data to other formats — 参数面板已生成；选项 6 个；缺样例时请自备输入
- `mgd77header` — **界面已接但未实测** — Create MGD77 headers from A77 files — 参数面板已生成；选项 3 个；缺样例时请自备输入
- `mgd77info` — **界面已接但未实测** — Extract information about MGD77 files — 面板已接；运行因缺少 cruise 数据失败。
- `mgd77list` — **界面已接但未实测** — Extract data from MGD77 files — 参数面板已生成；选项 19 个；缺样例时请自备输入
- `mgd77magref` — **界面已接但未实测** — Evaluate the IGRF or CM4 magnetic field models — 参数面板已生成；选项 13 个；缺样例时请自备输入
- `mgd77manage` — **界面已接但未实测** — Manage the content of MGD77+ files — 参数面板已生成；选项 11 个；缺样例时请自备输入
- `mgd77path` — **界面已接但未实测** — Return paths to MGD77 cruises and directories — 参数面板已生成；选项 4 个；缺样例时请自备输入
- `mgd77sniffer` — **界面已接但未实测** — Along-track quality control of MGD77 cruises — 参数面板已生成；选项 19 个；缺样例时请自备输入
- `mgd77track` — **界面已接但未实测** — Plot track-lines of MGD77 cruises — 参数面板已生成；选项 22 个；缺样例时请自备输入
- `mlconverter` — **界面已接但未实测** — Convert chrons to ages using selected magnetic timescale — 面板已接；--help 未返回标准 usage，选项以额外参数为主。
- `movie` — **界面已接但未实测** — Create animation sequences and movies — 参数面板已生成；选项 21 个；缺样例时请自备输入
- `nearneighbor` — **界面已接但未实测** — Grid table data using a "Nearest neighbor" — 参数面板已生成；选项 19 个；缺样例时请自备输入
- `nswing` — **界面已接但未实测** — A tsunami maker — 参数面板已生成；选项 22 个；缺样例时请自备输入
- `originater` — **界面已接但未实测** — Associate seamounts with nearest hotspot point — 参数面板已生成；选项 18 个；缺样例时请自备输入
- `plot` — **界面已接但未实测** — Plot lines, polygons, and symbols in 2-D — 参数面板已生成；选项 35 个；缺样例时请自备输入
- `plot3d` — **界面已接但未实测** — Plot lines, polygons, and symbols in 3-D — 参数面板已生成；选项 33 个；缺样例时请自备输入
- `polar` — **界面已接但未实测** — Plot polarities on the lower hemisphere of the focal — 参数面板已生成；选项 24 个；缺样例时请自备输入
- `polespotter` — **界面已接但未实测** — Find stage poles given fracture zones and abyssal — 参数面板已生成；选项 18 个；缺样例时请自备输入
- `project` — **界面已接但未实测** — Project data onto lines or great circles, or generate — 参数面板已生成；选项 23 个；缺样例时请自备输入
- `psconvert` — **界面已接但未实测** — Convert [E]PS file(s) to other formats using — 参数面板已生成；选项 19 个；缺样例时请自备输入
- `rose` — **界面已接但未实测** — Plot a polar histogram (rose, sector, windrose diagrams) — 参数面板已生成；选项 34 个；缺样例时请自备输入
- `rotconverter` — **界面已接但未实测** — Manipulate total reconstruction and stage — 参数面板已生成；选项 11 个；缺样例时请自备输入
- `rotsmoother` — **界面已接但未实测** — Get mean rotations and covariance matrices from set — 参数面板已生成；选项 16 个；缺样例时请自备输入
- `sac` — **界面已接但未实测** — Plot seismograms in SAC format — 参数面板已生成；选项 24 个；缺样例时请自备输入
- `sample1d` — **界面已接但未实测** — Resample 1-D table data using splines — 参数面板已生成；选项 20 个；缺样例时请自备输入
- `segy` — **界面已接但未实测** — Plot a SEGY file in 2-D — 参数面板已生成；选项 23 个；缺样例时请自备输入
- `segy2grd` — **界面已接但未实测** — Converting SEGY data to a grid — 参数面板已生成；选项 12 个；缺样例时请自备输入
- `segyz` — **界面已接但未实测** — Plot a SEGY file in 3-D — 参数面板已生成；选项 23 个；缺样例时请自备输入
- `solar` — **界面已接但未实测** — Plot day-light terminators and other sunlight parameters — 参数面板已生成；选项 19 个；缺样例时请自备输入
- `spectrum1d` — **界面已接但未实测** — Compute auto- [and cross-] spectra from one [or two] — 参数面板已生成；选项 17 个；缺样例时请自备输入
- `sph2grd` — **界面已接但未实测** — Compute grid from spherical harmonic coefficients — 参数面板已生成；选项 15 个；缺样例时请自备输入
- `sphdistance` — **界面已接但未实测** — Create Voronoi distance, node, or natural nearest- — 参数面板已生成；选项 18 个；缺样例时请自备输入
- `sphinterpolate` — **界面已接但未实测** — Spherical gridding in tension of data on a sphere — 参数面板已生成；选项 16 个；缺样例时请自备输入
- `sphtriangulate` — **界面已接但未实测** — Delaunay or Voronoi construction of spherical — 参数面板已生成；选项 16 个；缺样例时请自备输入
- `subplot` — **界面已接但未实测** — Manage modern mode figure subplot configuration and — 参数面板已生成；选项 13 个；缺样例时请自备输入
- `surface` — **界面已接但未实测** — Grid table data using adjustable tension continuous — 参数面板已生成；选项 27 个；缺样例时请自备输入
- `talwani2d` — **界面已接但未实测** — Compute geopotential anomalies over 2-D bodies by — 参数面板已生成；选项 15 个；缺样例时请自备输入
- `talwani3d` — **界面已接但未实测** — Compute geopotential anomalies over 3-D bodies by — 参数面板已生成；选项 19 个；缺样例时请自备输入
- `ternary` — **界面已接但未实测** — Plot data on ternary diagrams — 参数面板已生成；选项 26 个；缺样例时请自备输入
- `text` — **界面已接但未实测** — Plot or typeset text — 参数面板已生成；选项 29 个；缺样例时请自备输入
- `trend1d` — **界面已接但未实测** — Fit [weighted] [robust] polynomial/Fourier model for y = — 参数面板已生成；选项 16 个；缺样例时请自备输入
- `trend2d` — **界面已接但未实测** — Fit [weighted] [robust] polynomial for z = f(x,y) to — 参数面板已生成；选项 15 个；缺样例时请自备输入
- `triangulate` — **界面已接但未实测** — Delaunay triangulation or Voronoi partitioning and — 参数面板已生成；选项 26 个；缺样例时请自备输入
- `velo` — **界面已接但未实测** — Plot velocity vectors, crosses, anisotropy bars and — 参数面板已生成；选项 27 个；缺样例时请自备输入
- `wiggle` — **界面已接但未实测** — Plot z = f(x,y) anomalies along tracks — 参数面板已生成；选项 28 个；缺样例时请自备输入
- `x2sys_binlist` — **界面已接但未实测** — Create bin index listing from track data files — 参数面板已生成；选项 4 个；缺样例时请自备输入
- `x2sys_cross` — **界面已接但未实测** — Calculate crossovers between track data files — 参数面板已生成；选项 14 个；缺样例时请自备输入
- `x2sys_datalist` — **界面已接但未实测** — Extract content of track data files — 参数面板已生成；选项 11 个；缺样例时请自备输入
- `x2sys_get` — **界面已接但未实测** — Get track listing from track index database — 参数面板已生成；选项 9 个；缺样例时请自备输入
- `x2sys_init` — **界面已接但未实测** — Initialize a new x2sys track database — 参数面板已生成；选项 10 个；缺样例时请自备输入
- `x2sys_list` — **界面已接但未实测** — Extract subset from crossover data base — 参数面板已生成；选项 15 个；缺样例时请自备输入
- `x2sys_merge` — **界面已接但未实测** — Merge an updated COEs table (smaller) into the main — 参数面板已生成；选项 3 个；缺样例时请自备输入
- `x2sys_put` — **界面已接但未实测** — Update track index database from track bin file — 参数面板已生成；选项 4 个；缺样例时请自备输入
- `x2sys_report` — **界面已接但未实测** — Report statistics from crossover data base — 参数面板已生成；选项 10 个；缺样例时请自备输入
- `x2sys_solve` — **界面已接但未实测** — Determine least-squares systematic correction from — 参数面板已生成；选项 8 个；缺样例时请自备输入
- `xyz2grd` — **界面已接但未实测** — Convert data table to a grid — 参数面板已生成；选项 18 个；缺样例时请自备输入
