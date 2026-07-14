```mermaid
flowchart TB
    WAN(("WAN / SD-WAN"))
    MX["HQ1-EDGE<br/>MX450 (HA)"]
    WAN --> MX
    CORE["HQ1-CORE<br/>C9300X-48HX x2<br/>collapsed core &bull; OSPF a0"]
    MX == 10G LACP ==> CORE
    DCAGG["HQ1-DCAGG<br/>MS425-16 x2<br/>DC aggregation"]
    CORE --> DCAGG
    HQ1_ACC_1["HQ1-ACC-1<br/>MS130-48X x4<br/>IDF-1"]
    CORE --> HQ1_ACC_1
    HQ1_ACC_2["HQ1-ACC-2<br/>MS130-48X x3<br/>IDF-2"]
    CORE --> HQ1_ACC_2
    HQ1_ACC_3["HQ1-ACC-3<br/>MS130-48 x2<br/>IDF-3"]
    CORE --> HQ1_ACC_3
    AP(["Wireless: 80 AP (CW/MR)"])
    CORE -.-> AP
    MT(["MT sensors x33"])
    CORE -.-> MT
    MV(["MV cameras x40"])
    CORE -.-> MV
    classDef edge fill:#0b7285,stroke:#083f4d,color:#fff;
    class MX edge;
```
