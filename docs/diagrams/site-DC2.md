```mermaid
flowchart TB
    WAN(("WAN / SD-WAN"))
    MX["DC2-EDGE<br/>MX250 (HA)"]
    WAN --> MX
    CORE["DC2-CORE<br/>C9300X-48HX x2<br/>collapsed core &bull; OSPF a0"]
    MX == 10G LACP ==> CORE
    DCAGG["DC2-DCAGG<br/>MS425-16 x2<br/>DC aggregation"]
    CORE --> DCAGG
    DC2_ACC_1["DC2-ACC-1<br/>MS130-48X x2<br/>IDF-1"]
    CORE --> DC2_ACC_1
    AP(["Wireless: 4 AP (CW/MR)"])
    CORE -.-> AP
    MT(["MT sensors x40"])
    CORE -.-> MT
    MV(["MV cameras x22"])
    CORE -.-> MV
    classDef edge fill:#0b7285,stroke:#083f4d,color:#fff;
    class MX edge;
```
