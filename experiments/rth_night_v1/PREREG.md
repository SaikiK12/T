# PREREG: rth_night_v1 (R548), overnight relative reversion from the cash close to the next morning

Freeze with `lab.prereg.freeze()` before any real-data statistic. After that this file is never edited; a changed
idea is a new lane. **This file is not frozen in the authoring session: no `PREREG.sha256` is created, no real-data
run is made, and the only execution is the synthetic `--selftest` under `/tmp`.**

- **Registry id:** R548
- **Method id:** M572
- **Owner (single writer):** the session that froze it
- **Date registered (UTC):** 2026-12-04
- **Code:** `scripts/run_rth_night.py` (selftest: `--selftest`, synthetic fixtures under `/tmp` only)
- **Trials:** 0. This is a mechanism measurement, not a decision cell; no registry trial-count increment is claimed.
- **Mode:** mechanism-only. No P&L, costs, funding, spread, Sharpe, equity curve, or trading verdict.

## Question

After a Monday-Thursday regular NYSE session, does a name's overnight move relative to the control-group median
revert by 11:00 New York the next full session? This is a question about the shape of overnight price adjustment
only. It is not a test of capturability, executable returns, or any trading rule.

## What the author had seen / seen exclusions

- `data/rth_night/manifest.json` is an acquisition record only (Hyperliquid `candleSnapshot` 1 h and
  `fundingHistory`); it states that no returns, spreads, correlations, performance or other market statistics were
  computed. Only file schemas, the manifest, the universe and the earnings-event fields were inspected to write the
  runner. No price statistic, return, median, hit rate or result was computed on real data while authoring this
  PREREG or the runner.
- **2026-11-30 through 2026-12-04 inclusive are already inspected and are excluded.** No price, return or statistic
  on those dates is used, reported, or allowed to influence a rule. The measurement window ends 2026-11-27.
- **2026-11-27 is an actual NYSE early close** and is excluded as a full session (both as a possible D and, were it
  a Monday-Thursday, as P). The early-close set in the runner is exactly `{2026-11-27}`; no other date is treated as
  an early close.
- No real-data statistic was run while writing this PREREG or the runner. The only execution so far is
  `scripts/run_rth_night.py --selftest` on synthetic fixtures under `/tmp`.

## Data (read only)

Direct inputs are `data/rth_night/candles/<COIN>.csv` (columns `t,T,o,h,l,c,v,n`, hourly, `t` = open epoch ms) and
`data/rth_night/funding/<COIN>.csv` (`time,rate,premium`). The 76 controls are the rows of
`experiments/xyzwknd_v1/universe.csv`; the 11 treated names are URNM, DKNG, BIRD, BX, ZM, EBAY, BB, BOT, SHAZ,
NCLD and ICE. None of the treated names is a control. The earnings calendar is
`experiments/earnperp_v1/events.csv` (`ticker,filing_date`).

`data/rth_night/manifest.json` is frozen by sha256 below, as is every direct candle and funding CSV, the universe
and the events file. The runner verifies each manifest `sha256` entry before the real run. **Funding CSVs are
provenance-only inputs: they are hashed and never read into any calculation.** No funding, cost, spread or net
return exists in this lane.

```inputs
ca57b1f3d9860e2dce7250d313135db1e573165a45fc681e29e3a5538b204a96  scripts/run_rth_night.py
b5e0700e75432eb3b651e6ab22295f2519ad8b16601fa824fa0f03f05ab1539a  scripts/xyzwknd_rule.py
831fe1dfa2c794bc0467137bb10f9395895ecddecfffcbc860b2c6273faae18d  lab/sessions.py
bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34  lab/stats.py
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508  lab/prereg.py
746d69923e55a68a5fefad555afba4647eac8b41d355b460edaaa73c1f611373  experiments/xyzwknd_v1/universe.csv
4b235017a007d9f263b2e7402e49b8463c0c7f0b02ba76610b72bbcd79b8fbcd  experiments/earnperp_v1/events.csv
b00ce7d2e72ca64c28304a199e538430805e94c6a2721c93efc9623e55dbba7a  data/rth_night/manifest.json
144c200c7551eaebc8c30f954f8637eb40958405b327332cee1cf20aac40f763  data/rth_night/candles/AAOI.csv
6e7fa03e8523acccb7e5ec7c8268f51010cc3fcbe86f44972bfeffa6cd323211  data/rth_night/funding/AAOI.csv
13f7cd87276ff36fb182edafb71ea5c766d61c19cab0f6bc0290cd708ef5be75  data/rth_night/candles/AAPL.csv
9c65520a5ed231b773fac7d8db7d289a975ca315bae5f677a1a2ac941742f37b  data/rth_night/funding/AAPL.csv
70b86e31b67dda98b5ab3cb46bc75e81ba560822dbe3f31160b225f61f939b9e  data/rth_night/candles/AMAT.csv
edd0c5dda63f07299bb367f0abd92b395a478ef26be829ef24e38ab6e8a47182  data/rth_night/funding/AMAT.csv
731bada9d461303a8afb954c58090d79c9fdbe93ce8364136b867bed3c06c726  data/rth_night/candles/AMD.csv
9e18fe823e8378603bef6196823f767a1adf45b5bf8ef0e87579cbfc9a3a1e71  data/rth_night/funding/AMD.csv
b96467fec914297345f6e73009a26fd55d6609ae2c0feab576c1b530c4ae54ab  data/rth_night/candles/AMZN.csv
7e47bab99464a35246964a3e4a71a99aab2063e170befe04af6f1aacc98c2f1b  data/rth_night/funding/AMZN.csv
0f7267cabe5bb8786836f17b7699ad53b3c542554decf0d500ed64b6a7ee813b  data/rth_night/candles/ARM.csv
47423699eea7f1079b58e362be41726e6d7762b3b1bd48446f817464cd86d901  data/rth_night/funding/ARM.csv
87d41f964a873027cb967780ea28a1ff4d078cd3989d5b07ea443a85aef2fa6d  data/rth_night/candles/ASML.csv
d621243e0697eaece6c64dc9b8f034595f3f92e2c68eb41b6774d928ce442db7  data/rth_night/funding/ASML.csv
bda4516c6bfdc3afe6b9ad248a1c3974bf696e92e1fbeb617c4ee16cb70c119d  data/rth_night/candles/AVGO.csv
503a613be52d5063b6ff206d62c16e860f1040162c9a9d2975df721565724da7  data/rth_night/funding/AVGO.csv
b020692bf2ca81df3a5a777f0683f206ab60004216279db5e8de6b8c1d7088bc  data/rth_night/candles/BABA.csv
f966cf89c5864b0cc2c946487630e534aecea21f600c11b3c3b981e482e123eb  data/rth_night/funding/BABA.csv
070f06e7e90eda11c517c279678d7aa074365d562fc13e93a582abb62eb53b86  data/rth_night/candles/BB.csv
85a6e64208af4e003dc4a4f623926ef2c6396ebebba5c6ad43c15a394d9b1f31  data/rth_night/funding/BB.csv
f4b91c8c6a0cdb5842e132c43c7e88db389cf6dfb4a86a25d33f5cf959169b44  data/rth_night/candles/BE.csv
787c440c34a812838a4f5a1eaeb3bb3941920933766765316a3ee94a166a3bfe  data/rth_night/funding/BE.csv
4778ebcfcc5a17e92fff16a7d27f2f8e59f03c9d5ae866298612bd4f6d78eab8  data/rth_night/candles/BIRD.csv
bf7c3c71f24cd0e6efdd14228233d87281b0f9e2c03cf0054942749de198a564  data/rth_night/funding/BIRD.csv
9316efcd10ce0ceef95352e27ebad6c9dae4e39b7b04bf62d351f1913d1ee921  data/rth_night/candles/BMNR.csv
013733093e3a0b2fc01195ae849ac67cfe7cc5e99c890475c2edcafaa850fb7c  data/rth_night/funding/BMNR.csv
23326c1c8fe4e9305f626f592439f2fcf932d217dc18bd3be43ca9dbbea6fa9d  data/rth_night/candles/BOT.csv
04f963d809e83dbae4e32af6222cf31a42ab128f30a7ee272f201a3b9d5ef666  data/rth_night/funding/BOT.csv
ce7486908b3117a8cca4e3f44dafaec5aa2c73532f128b67e7edba85e50aea08  data/rth_night/candles/BX.csv
9a9e8389993be1a5afc0636069c18cc2fba9cb7eaf54ea8ff12df64dcc2f4e1d  data/rth_night/funding/BX.csv
e038a1b1527c6ce37e7b09ad80799c5c78846857c6771c8143737a3a6cd0a3f9  data/rth_night/candles/CBRS.csv
4aa4ae2ef821ebf6ac091ecaa635d0487e011641ae402272bee118e75cfe57e7  data/rth_night/funding/CBRS.csv
75d1bcabe8b3bfcebbe11a3ba7c79e6985ef4f475fe0ecbc59300ab40827cfc5  data/rth_night/candles/COIN.csv
a0b0bce3ddfd955eb25f54646bffb172991edc81b2b1af6c77f828ecf9c44fa4  data/rth_night/funding/COIN.csv
10e9c5f37a5e788dff2881bea7b6c75131742cafd63fc86c5b5a7aa724211eec  data/rth_night/candles/COST.csv
2cde8f1d6363f1717320bd23261c552465617b933c9adf485a6cf3a5a7ec893d  data/rth_night/funding/COST.csv
212a8b52a7caf50e39eacee698a08a1877cfe7f7479ea149f00738c1976e5eb0  data/rth_night/candles/CRCL.csv
41c28e09919de212fa452edb667602552da6f289ca8b05da4ea7e085a71a1b43  data/rth_night/funding/CRCL.csv
5212da928a14a59c37d38b70ab6b3fc77149a5b7fcad16fd9c7d0dd55f606520  data/rth_night/candles/CRWD.csv
737c4c2926552643d3c4d06cab10be82834973546045ef323a8fac70ab4430f3  data/rth_night/funding/CRWD.csv
0ad83fb81eb71d09197566f71fd1607b50aede55c3d1f360a7a93467dbfded0f  data/rth_night/candles/CRWV.csv
5eff3733acce7eb31f1388cdd4669bde7fa351c7b33e7002c96475b62db67586  data/rth_night/funding/CRWV.csv
7e3c5a1780a53e702726cd99df95db59dc604e37c59e553a88ce4a1b3b8674c5  data/rth_night/candles/CVX.csv
8e2cd3b2c77e1993cae4524abea20757919fea54006a5568cab04607fcb03c72  data/rth_night/funding/CVX.csv
8319c47506bdbcd5de02914df39a35bbe01d665736eb8180f469cc42972e3a7c  data/rth_night/candles/DELL.csv
02788351165ef47fe404bac98a367a4b976bc6aa4262c81b8c9b78e1ae2674ab  data/rth_night/funding/DELL.csv
656d162617628d979d7df8a7fb6cb719ae84dbd54e820daf450972ca389d4a40  data/rth_night/candles/DKNG.csv
fb92f641afd064fee25b7558e87b1e28096113a1322172e888fda0080175ffc4  data/rth_night/funding/DKNG.csv
a82eafb637511544d87c9f4204abc8d2a7b1c72e639a29e7b62d43b0d2abd60d  data/rth_night/candles/DRAM.csv
b59b03fef79b01346392bcda05a2a6733ee72b1e9ad1a152d708c3696746f1d8  data/rth_night/funding/DRAM.csv
36b302cccc6a23f9c4de9fa445b5025112c21f7f2c546aec913ffc2f94fea77b  data/rth_night/candles/EBAY.csv
a8463f33f91346a2024058bb8f7dade0b72e9494ade2a5b534b3f1a31c7d1738  data/rth_night/funding/EBAY.csv
9a890f42f6ceef55075009c3335ddefb11189a5f73e542e27ae0d170e0d8e723  data/rth_night/candles/EWJ.csv
198dc55503bd3240dae3ed75462a882a62b54ce40d900b4bf488502dc1aa8c9e  data/rth_night/funding/EWJ.csv
7923b17eebd8895e68726dc8f290d9e315e219633efcf511a509d7f54446c240  data/rth_night/candles/EWT.csv
d810ca76400dfa95d9207853a258451750eda3df7a8eaa8dbf516ea0ebed57b5  data/rth_night/funding/EWT.csv
2204e24a11a361b81fe2b711017f887b608c869c7e36287c5a316ee17b3f04b8  data/rth_night/candles/EWY.csv
cd63b1bb56ee648bf0a1fc2f7666c5d60d220aaa045f89a91f8f7bbe34ebed42  data/rth_night/funding/EWY.csv
0e6cfcaf71c39513725368a5a81fd8fa5932117f4c8aedbf72da2fe48598c841  data/rth_night/candles/EWZ.csv
eea667b9586590451df55e2a0e3266d53de4ceca08197bd97dfe8c423a938e03  data/rth_night/funding/EWZ.csv
f0d72db45172bf5c3f4b10b6ad34bc0013efd72fb573a94a44e1d623937f6ca7  data/rth_night/candles/GEV.csv
90e82b448c72b7a2df641a3a3d52e466052d5e0d007ca58510cfe7825291269a  data/rth_night/funding/GEV.csv
4063229df1efc57456d99c43ab55b5d1d3c8d444ff925e45dcb4fec802f0c509  data/rth_night/candles/GLW.csv
a5173c0d44084c42082c6c3b56cb193faef00fcae4bf0f789f5bf338963d7327  data/rth_night/funding/GLW.csv
40f3f7aebfe5d5be194b583834f68babc31920b2fa4fe64fe4da096f87eebad5  data/rth_night/candles/GME.csv
aec0c94fb5c57b0ddcc663fa515fd7a22228e8f8c69afc4b56b24279c3d62212  data/rth_night/funding/GME.csv
d725fabafba40d5391f819dc22a86ff26f68cd923f6de69550eba04d00741c22  data/rth_night/candles/GOOGL.csv
6088a288e11518e763787f76f2da2153e33b082cc518338c352e3ce7d84c78d2  data/rth_night/funding/GOOGL.csv
9b82c443923e609fb20a4cfa14a0d2147ba28f4500ff1e4a0f90c8241104de0d  data/rth_night/candles/HIMS.csv
990e0b3ad396c77bd937461986a397237ec8e445b2f4574403ca1070d56ce0e0  data/rth_night/funding/HIMS.csv
393a0784e26deead8aa81c8b53ab0f4b67d97051063d08611c7fa23cedbf7350  data/rth_night/candles/HOOD.csv
2b1ae4c6fc00c65ed51d3b4a16e507bbe6ad5fc41520170c5b59e2dc96708025  data/rth_night/funding/HOOD.csv
7e9387f5fe56446ebb3714d18ea2bfbc6ec9f935729194d6edddec90b30dfe54  data/rth_night/candles/IBM.csv
56167b8b8fcd3beef154bc21ca3e192f6522ca60cf46f31d5d3188fd8614471f  data/rth_night/funding/IBM.csv
34b7d567fcf9d9d75d63ba088e3ea5526c0a106ee599c9e795fa1f0df4c14f6a  data/rth_night/candles/ICE.csv
fa8aa5d801d0f15c82c6e61db8893eb8c4687d292c1bf19863c76272add6dc34  data/rth_night/funding/ICE.csv
d049980f4a29609845fff495b5ab8d09b216650ab3d3047170211fe6b6663bd0  data/rth_night/candles/INTC.csv
4217c24ddd5570728312932bd035d241f27763b38ae5ece56a38b558cf358300  data/rth_night/funding/INTC.csv
70ed967dbef0d175eca86f19c2d522e76f6d2d119fab1275efd1428b9802491e  data/rth_night/candles/IREN.csv
99353447d1278f656bde0a6abfe089bcacdbda6b9c02181f96f15ac4d2604f57  data/rth_night/funding/IREN.csv
363752c71053b150499844ff4fd2d2c9c66d308c164af01b6e20bd4f25dbbaac  data/rth_night/candles/KORU.csv
85815f0fa4a1fe03f936995cbc1f4662c89834d0d4a507b7eae8cb8d6ea11a95  data/rth_night/funding/KORU.csv
22be7f875dd721ec8a4eec5e3bf5144887cd8745db994580d90f8ca32f978737  data/rth_night/candles/KSTR.csv
dd3c0424a450070478f33512e6ccad6f9f252e77585c2e0e9a0a2e46239350e6  data/rth_night/funding/KSTR.csv
b13a2df33eb40c033c9a83ddda8cdcc1406fb8421a83c3464e85dc0ed4b807e6  data/rth_night/candles/LITE.csv
d1312a48bc5a3d18f206cb1e119f294c72eb13b4b9969c1536959ebebc967856  data/rth_night/funding/LITE.csv
3a4e9272a70fb4c2f84ca0bbbc3161ab0b3819f4d820d85b24208e49752758b4  data/rth_night/candles/LLY.csv
772f165677b1df05631901cd1455c943e611e14246f66424eb65b3ed6c1386f9  data/rth_night/funding/LLY.csv
cac8fe318ac0d0a696da3bfc6170f098b9f65efd1ff13a13a306592fa8be53dc  data/rth_night/candles/LRCX.csv
55573b105c0516c0595ddab75251fe3d2624ccd25b563a28785c8900d04e6cd4  data/rth_night/funding/LRCX.csv
159c86da5afa6aea33c890db1ad710b251a4661f38cb8693a5c97a2119436a8d  data/rth_night/candles/LYTE.csv
038445c2d9d2423f8622ddec30e0c9d77e184557d3c6941369c13016f1ec9212  data/rth_night/funding/LYTE.csv
17086b51422a48d60f2b93a235848b4a4bf6dc3bb74b432fce5fabd6becab2d6  data/rth_night/candles/MAGS.csv
e8e090f5e420a6b60fad036f0c93b7ac419d123120a65551e330aa644c868de7  data/rth_night/funding/MAGS.csv
a0024ec8e358584bbad4d82bc5e23268404b1156b00db6b35a6128bf4542f6bf  data/rth_night/candles/META.csv
31e93a64e5ad52d1a3cb9490cbc271fcec957636641e2b4374e7575a89b9b2e7  data/rth_night/funding/META.csv
9c6937f43afa91e7cbb6d5db102403a52d95f07befccd5df446a58a25b91ffc4  data/rth_night/candles/MRNA.csv
52b284bc42048f3570ecb60b678ef0789659c7e0f3fb57596c182f31a7f5d394  data/rth_night/funding/MRNA.csv
d6b1ec33c21be85de0b5a1371951af1a9be2dbe68ddc4cd2e8d817f2fb38858e  data/rth_night/candles/MRVL.csv
c80f11daf0209955747cfff805374a8f0b4fe6fb70edab86430c5a941a4fd15d  data/rth_night/funding/MRVL.csv
54bd26f912953ed29bdda70e2ac69d491b8ee6577da6fe45729766e9e579bdeb  data/rth_night/candles/MSFT.csv
6ff2b7f4515f894ab0fdab6c87c1ac20c708ae600bec03e686f4d058fb633e6e  data/rth_night/funding/MSFT.csv
2fb71373aaf0370e8619a580478e436950dc2243958e6202c2e6ae36b2086e95  data/rth_night/candles/MSTR.csv
daeaf6c52d90131af272d924d62cc3c9b32b7ad2d9088081d6c097c22dbdb7eb  data/rth_night/funding/MSTR.csv
7eea51f9a3f01d5126d24ecf942147dec8af78707a824d23fb776bf4e572a502  data/rth_night/candles/MU.csv
f9a4080c67d8278e07ea4986950ef35d704c1dd0af123dc9b5a8092ad9e176c3  data/rth_night/funding/MU.csv
5994311502dcf037335ebf2ecc73b0eb12d34a65b92ca995e8de15c09ed2525a  data/rth_night/candles/NBIS.csv
1197da21bf07e6e9583542685f7519eaa355c5faedea8fb92e078e2da0f2f991  data/rth_night/funding/NBIS.csv
a60fdaf4203124e5a725951e80b21b15308e7c1d4aae78623f216ac984fcdde5  data/rth_night/candles/NCLD.csv
659844aa17b8dd256e896c58d6e2fb1928ec257ab134f0bf57350698771932ee  data/rth_night/funding/NCLD.csv
e02034976bdb8a99cf8121a0726713b73e9feeef2760a33b0c429171e62d8929  data/rth_night/candles/NET.csv
46f297c1fc77a0b3de032206a121de8c1cdeffa967c311dbf1504ce998316b53  data/rth_night/funding/NET.csv
7e5419ec190e3a3143d8ea8f5786f394c79088b5dec8756842deb5fe7b35bceb  data/rth_night/candles/NFLX.csv
d5779a993a94d0bc774d3de31ca91b1c23dd133fe1ac7b683f469f03e7cdf312  data/rth_night/funding/NFLX.csv
9947c0aad182f565155be521334e5a6704ccde4ba026937d7f4f4342f98416f5  data/rth_night/candles/NOK.csv
0c8d61c78588a3b65c1b04d9ed623717674e300c66247ba8bdd91821284e84f6  data/rth_night/funding/NOK.csv
7e69344fb660f6bbcb3d8f1ea13366f0cf3b459d1273e4daa63bb2982c38d6cf  data/rth_night/candles/NOW.csv
290ad76db0da2c5ead5f29c6ed49c309fe19645b2462dbebbe48442944a1cf9a  data/rth_night/funding/NOW.csv
04d674cba0610c61074d266a4ecb3a923493a84654e27cef013b13bfca2e5fc9  data/rth_night/candles/NVDA.csv
5e43a8eed3feb7cbd9a832546ef61568b00914cc3e68b530c6a7d059c4e118e3  data/rth_night/funding/NVDA.csv
6d18b62cabc403b807ab614da40233b1248e9a22f71d16c453cdc1ff0b067878  data/rth_night/candles/ORCL.csv
878755c2190af4353447881c3779e454b6ecd1d98dad97c2af57f5a8173c3e7d  data/rth_night/funding/ORCL.csv
e8ca8b3aa3e379bf2e883c91533eee89c52ad5639d44ccfb05aa37a2631762f1  data/rth_night/candles/PLTR.csv
d45dbffa5039015214ff87161ec4f53a13cb6319c4a4d8767e1cd091abbe30f6  data/rth_night/funding/PLTR.csv
459a5c12611a630922124ec2ed746a7d6bb4b89cb2d3faae018e1cd588f59158  data/rth_night/candles/PURRDAT.csv
9c3165cd8708a4e02699b919c0d827ae5e3ab80ddeec4ed4158af4615b54946a  data/rth_night/funding/PURRDAT.csv
b5b152ec9b25abf40041ccac7bd3a6fafcd17f76b2db416cc3837f9799f8c2dd  data/rth_night/candles/QCOM.csv
4baa1cd7ce5f0d1c98a8de9771d52b3e4c41fd60e10ee6eb49a07834790ee9c9  data/rth_night/funding/QCOM.csv
4c5c30597c02d3f5a2a06a3975b6eba97fb6891daa73ddac7e36f4907a10dc86  data/rth_night/candles/QNT.csv
3313fa430ebec0a47b03fb4924a65f38c9ec455ea01b5977ce40f71d868d6195  data/rth_night/funding/QNT.csv
bdc5c03df2ca4c05c6dbcc43284ffd9ba1b478953925c2a25e7f0696f67dc8d9  data/rth_night/candles/RDDT.csv
705902340d790dae19dc97c594363324639a6ae8c7fcd1419b0d3eccf44c4b15  data/rth_night/funding/RDDT.csv
a23e3fbe54a3fce5bb654a2dd9975fc0fc19aa9d8480d2083e24aa3b0870b05f  data/rth_night/candles/RIVN.csv
314ed8e36b07959528d82a4981fb20841d39d6fc3803b7f13376819737427608  data/rth_night/funding/RIVN.csv
a314282d5132d24f2459404bec7a147dea88fa54af00b7037c58dd28041fea06  data/rth_night/candles/RKLB.csv
43ab08f38672481406a0a38d35797243d31b6fb8d86e19d549b86847d801b720  data/rth_night/funding/RKLB.csv
aafb9222e6d08727f2cfcdcc5ac7d96b36715293adf9631289745945280a29ca  data/rth_night/candles/SHAZ.csv
29a6c2010d0f4ebf6b3fb145713958716e9f2c2779c72723afb4721408c5d48e  data/rth_night/funding/SHAZ.csv
16bd0cdc7e4f0141359abd7d02ec738778cfb27d488c13c383079e9f224c9396  data/rth_night/candles/SKHY.csv
5d77702ecb05eab0d6f34a12746477e21d3057d43ff748cf9b70ed37eb3597b2  data/rth_night/funding/SKHY.csv
6dfdf11e323e4b7261e30af86d60de8f5ca06dcecac717bcef969be6cb3b32f3  data/rth_night/candles/SMH.csv
36c213eef8c0714cd7408517a7016ff71ab93587b5033f2430e54d450782b657  data/rth_night/funding/SMH.csv
3795eac413f4bd16e55c12ce1a13c1b0af96855649adc34c00dc1640faff374f  data/rth_night/candles/SNDK.csv
45cbe42357126117bce87c96d7f517f197aaf8f997363d274f315cbc0cf31a7e  data/rth_night/funding/SNDK.csv
b7a01514098670aeaa0b35aa13fac6865e978817562f498f91abb06f22c32319  data/rth_night/candles/SNXX.csv
2e99eb6ae72381e972593f87f71733a52d1453d9631fe97b1fe73f797a7109ff  data/rth_night/funding/SNXX.csv
5004269970d4a11f696d328d398bc42b24177f7a913471b838aa67695a1eeb6e  data/rth_night/candles/SOXL.csv
c01c0c7473029055ef59b2b700076bb41dc25043dee02c84dbc64a32a0e22c61  data/rth_night/funding/SOXL.csv
69adc8639f42e753a8b8271013173d502af8686086ee3e89502d7f46012eec7a  data/rth_night/candles/SPCX.csv
4af35b41e92cfa1e8ab095c78a57b0e144f4bc77187d9d48b2e14195c13a8da5  data/rth_night/funding/SPCX.csv
74265d89667658357bde20f141463e45f2704a8a3675ed6111f353b6a0730eec  data/rth_night/candles/STRC.csv
b377526bd8248ba56d75764ab168faf800d79d55e8cb2c0636f0f0a5da8c057b  data/rth_night/funding/STRC.csv
59d21fb6f7fb5839e396bd59cff0f2d6ca4f2def1c9fcac363a21298845c6cb2  data/rth_night/candles/TLT.csv
be959b1c33aed53c91e94087078e42a4b313dc92c9df32a174ad37e4b699c498  data/rth_night/funding/TLT.csv
574490027df73bb0b980b288fdaebc1ab7a6924b2e210df7286da7f0417ef6f1  data/rth_night/candles/TSLA.csv
b27de38f35da7bf7eca998abbb80b529646b2447328059c8483b504c46ee46c1  data/rth_night/funding/TSLA.csv
99f05287d91bdbd43fbe28fbf8cf4ad68d3ea22bc44b292d51ab4b1fd9c4a944  data/rth_night/candles/TSM.csv
47489c7d9592375001d6cba3957466c6225b3ef6ff19f3549e138d049ffdbc2b  data/rth_night/funding/TSM.csv
cc7ccf24d8ee3edbc6a975cd71a94e356f4294fc4579d4d9e6823b4ca38e63de  data/rth_night/candles/TWST.csv
314d67567fa8479cc3f365eac4c6d2ecc795210feeb0a32f5a8d029723ce4f26  data/rth_night/funding/TWST.csv
9fbc86c3654f51ebf9629352526cd6718e425ca232288b2c1d400aa2f832a378  data/rth_night/candles/UMC.csv
b1613c405afdc3d7ab52f348d548ef576b61d59b7cac9625d28d5250a4676145  data/rth_night/funding/UMC.csv
605cb4af3f1dde2bd8c46a881f977f8fbaa4ab687c388cf366d467ddcb43379d  data/rth_night/candles/URNM.csv
3d87bfb466d2c9153edeebcd828809a8cf861423f27a126fc411c6b05189ec51  data/rth_night/funding/URNM.csv
8d9729340b57af6ec64a8197237dd294f88bd393c9fa962812180ebffd64c903  data/rth_night/candles/USAR.csv
eb20dd34fc1330f66de3240898d23e1e66c30f77544f0f02a8ddf3d7e0740a1c  data/rth_night/funding/USAR.csv
4afed8fa021a94a901d385d82ae1ab52332cc3f902326efe19b88b35ac800049  data/rth_night/candles/WDC.csv
edcc564fc62cd420974ad332a9d5099720e025fbb057316274941d224ffe9f50  data/rth_night/funding/WDC.csv
e8f0e1b4ac61821896bf38133d8df7375ea4af8493726e0cf8570b48889d56cd  data/rth_night/candles/XBI.csv
ac56176bb504ad8f208f94be7bd2f5b6c92cf04871f65af202285981504ae027  data/rth_night/funding/XBI.csv
e40fd7d35a9b7660c41cfcdb47d197d69767559cf0a55b00cd11ade725c8b3e0  data/rth_night/candles/XLE.csv
f94c470c464d80eb0033f2024002dbaad5a289e5ff1d401d95cde40824bc0544  data/rth_night/funding/XLE.csv
bade2fd8ac618711fa4b63eb678ce65d6c990f9514a3ca9b99578496a2dc3ea0  data/rth_night/candles/ZM.csv
80edb7d7f8e7b67e553e9c3874d9cbb9ac073044d0b1667d9059bf6fd430c537  data/rth_night/funding/ZM.csv
```

The candle/funding hashes are one pair per symbol for all 87 symbols (76 controls + 11 treated), 174 CSVs in
addition to the manifest. `data/rth_night/manifest.json` also carries per-file row counts, first/last timestamps
and sha256 for the same 174 files.

## Window and calendar (exact)

- **Window:** P dates **2026-10-26 through 2026-11-27 inclusive**, mornings only (the D-side prices are 09:00 and
  11:00). **2026-11-30 through 2026-12-04 inclusive are excluded as already seen.**
- **Full session:** a weekday that is not a holiday in `lab.sessions.NYSEHolidays` and is not in the explicit
  early-close set `{2026-11-27}`.
- **P:** a Monday-Thursday full session in the window. P is skipped when it is an NYSE holiday or the early close.
- **D:** the next full session after P. A night is used only when D is a **Tuesday-Friday**, D is on or before
  2026-11-27, and D is not in the seen exclusion. If the next full session is a Monday (or falls outside the
  window/seen dates), that P has no night.
- **Night id:** the P date, ISO `YYYY-MM-DD`. Times are New York wall-clock with DST, converted through
  `scripts/xyzwknd_rule.py`'s `NY = ZoneInfo("America/New_York")`.
- The window has 20 Monday-Thursday P candidates. One is an NYSE holiday (Thanksgiving, 2026-11-26). One more has
  no Tuesday-Friday next full session: P = 2026-11-25 rolls past the holiday and the 2026-11-27 early close to
  Monday 2026-11-30, which is also seen/outside. **18 nights are eligible** before price or earnings exclusions.
- 2026-11-27 is a Friday, so it is not itself a Monday-Thursday P candidate; its binding effect is as an excluded
  D for P = 2026-11-25.

## Earnings exclusion (exact)

For each night and each name, the name-night is excluded before pricing and before the control median when
`experiments/earnperp_v1/events.csv` contains an earnings 8-K (`form == "8-K"` and item `2.02`) whose `ticker` and
`filing_date` match:

- the name's event ticker: `us_ticker` for controls (so `PURRDAT` matches filings under `PURR`), and the coin itself
  for treated names; and
- `filing_date == P` or `filing_date == D` (ISO dates).

A filing on date *d* therefore excludes both the night whose D is *d* and the night whose P is *d*. The events file
is used exactly as hashed; it is not extended or repaired. Its latest `filing_date` is 2026-11-10, so later filings
are not represented; that is a data limitation, not a rule change.

## Prices (exact)

`price_at(coin, day, hhmm ET)` is the close of the last **volume-positive** (`v > 0`) hourly candle whose **open**
time is in the inclusive window `[target - 3 h, target - 1 h]`, where `target` is `day hhmm` in
`America/New_York` (DST-aware). This is R462's `price_at` (`scripts/xyzwknd_rule.py`) after filtering to
volume-positive candles. It is NaN when no such candle exists or when the selected close is not positive. A
zero-volume candle is never used even if it is the latest. A name-night needs all three prices; otherwise it is
missing and is not used.

Targets (New York): **R = 16:00 P**, **S = 09:00 D**, **X = 11:00 D**. Let `P_R`, `P_S`, `P_X` be those price
levels (the letter R is also the name of the overnight return below, as in the lane specification).

## Features, formulas and aggregation (exact)

- **W** = `1e4 * ln(P_S / P_R)` (bp). **R** = `1e4 * ln(P_X / P_S)` (bp).
- **Control median:** for each night, the median W over priced, earnings-eligible controls. A night with fewer than
  **10** such controls has no median and is dropped; no name is selected on it.
- **relW** = `W - median_W` for every priced, earnings-eligible treated or control name on a median-eligible night.
- **Selection:** `|relW| >= 50` bp. **side** = `-sign(relW)` (so `+1` when relW is negative, `-1` when positive).
  **reversion** = `side * R`. No funding, cost, spread or net return is computed.
- **Per night:** `n_treated`, `n_control` (selected counts), `treated_mean` and `control_mean` (mean reversion of
  selected names in each group), and `differential = treated_mean - control_mean`. A group with no selected name
  has an empty mean; the differential is empty unless both groups have one.
- **Reported:** raw R by group (mean and sample SD), reversion by group (mean and sample SD), hit rate
  `sign(R) == -sign(relW)` (equivalently `sign(R) == side`; a zero R is not a hit), counts, per-name blocks, and
  chronological halves.
- **Chronological halves:** median-eligible nights in date order; the first half is the first `ceil(n/2)` nights,
  the second the remaining `floor(n/2)`. Each half reports night counts, group mean reversion, mean differential,
  group raw-R means and group hit rates.
- **Differential uncertainty:** `lab.stats.newey_west_t(differential_series, lag=5)`, where the series is in night
  order and is NaN on nights without a two-group differential. The summary records `(n, mean, t)` and the sample
  SD of the observed differentials. This is a descriptive HAC statistic, not a trading verdict.

All inputs are historical public candles of latest-vintage acquisition, not point-in-time membership. The control
list is the frozen xyzwknd universe; no delisted-symbol or survivorship correction is claimed. Missing prices are
never treated as zero or fresh.

## Outputs (exact)

`experiments/rth_night_v1/results/trades.csv`: one row per selected name-night, columns `night` (P ISO date),
`coin`, `group` (`treated`/`control`), `W`, `R`, `relW`, `side`, `reversion`.

`experiments/rth_night_v1/results/nights.csv`: one row per median-eligible night, columns `night`, `n_treated`,
`n_control`, `treated_mean`, `control_mean`, `differential`.

`experiments/rth_night_v1/results/summary.json`: lane/registry/method, `trials: 0`, `mode: mechanism-only`,
window and seen/early-close exclusions, calendar rules, counts (P candidates, holiday/early-close/D skips,
median-eligible nights, nights dropped for fewer than 10 priced controls, earnings exclusions by group, missing
prices by group and coin, selected counts, nights with each/both groups, priced-controls-per-night min/median/max),
group blocks (n, raw-R mean/SD, reversion mean/SD, hit rate), the differential block (n, mean, SD, Newey-West
lag-5 n/mean/t), per-name blocks, chronological halves, the earnings exclusion records, and sha256 of the
manifest, universe, events and every direct candle/funding CSV.

## Multiplicity

0 trials, 0 variants, 0 parameter searches, 0 registry trial increment. The 50 bp threshold, 10-control minimum,
5-lag HAC and the window are fixed here before any real-data read. There is no holdout, no null model, no
randomization test, and no cross-family selection claim.

## Primary mechanism screen (exact)

The mechanism is **present** only when all three hold on the frozen measurement:

1. the treated group's mean reversion is positive;
2. the mean per-night differential (treated minus control) is positive; and
3. the treated hit rate is strictly greater than the control hit rate.

All three true -> **DATA_PASS**; otherwise **NULL**. This is a mechanism screen only, not a trading verdict. The
summary records the three values and the outcome. An empty group or empty differential is NULL.

## Stop rules and future lane requirement

- This authoring session creates exactly `scripts/run_rth_night.py` and this PREREG. It does **not** create
  `PREREG.sha256`, does not freeze, does not touch registry/methods/journals/data, and does not run real data.
- Before the single real measurement, `lab.prereg.freeze()` must create the sidecar. The runner then calls
  `lab.prereg.verify()` first, verifies every hash in the `inputs` block, and verifies the data manifest's
  per-file hashes. A changed PREREG, code file, or data file is a new lane id, not an edit.
- The lane ends after that single frozen mechanism measurement and its three output files. No new threshold,
  instant, group, date range or exclusion may be added after seeing results.
- **Any trading lane needs a new registry id and an explicit cost model.** This lane's numbers cannot be used as a
  trading verdict, as evidence of executable returns, or as a substitute for forward paper evidence.
- No real orders, no money movement, no credentials, no data edits, and no registry/journal edits under this lane.

## Selftest

`.venv/bin/python -B scripts/run_rth_night.py --selftest` builds synthetic fixtures only under `/tmp`
(`rth_night_selftest_*`) and never opens `data/rth_night` or writes `experiments/rth_night_v1/results/`. It checks:

- the calendar: 20 Monday-Thursday candidates, 18 eligible nights, Thanksgiving skipped, the 2026-11-27 early
  close not a full session, P = 2026-11-25 rolling to Monday 2026-11-30 and being skipped, Mon-Thu P / Tue-Fri D,
  and no seen date used;
- `price_at`: volume-positive filtering, the inclusive `[target-3h, target-1h]` open-time window, staleness,
  positive-close requirement, and America/New_York DST (09:00 ET is 13:00 UTC in July, 16:00 ET is 21:00 UTC in
  November);
- ticker mapping (`PURRDAT` -> `PURR`) and earnings matching on P and on D;
- an end-to-end synthetic measurement: a zero control median from 12 controls, the 50 bp selection rule,
  exact W/R/relW, side and reversion for positive and negative relW, a treated earnings name-night excluded on P,
  a night dropped for only 9 priced controls, per-name and group blocks, raw-R means, hit rates, chronological
  halves, the Newey-West lag-5 block, 33 synthetic data hashes, and the three output files under `/tmp`.

Selftest result in the authoring session: **PASS** (calendar, price_at, earnings exclusion, side/reversion,
end-to-end synthetic measurement and outputs). No real data was read.