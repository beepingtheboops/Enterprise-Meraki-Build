```mermaid
flowchart TB
    WAN(("WAN / SD-WAN"))
    MX["BR1-EDGE<br/>MX95 (HA)"]
    WAN --> MX
    %% branch: MX is the L3 gateway
    BR1_ACC_1["BR1-ACC-1<br/>MS130-48X x3<br/>MDF"]
    MX --> BR1_ACC_1
    BR1_ACC_2["BR1-ACC-2<br/>MS130-48 x2<br/>IDF-2"]
    MX --> BR1_ACC_2
    AP(["Wireless: 30 AP (CW/MR)"])
    MX -.-> AP
    MT(["MT sensors x15"])
    MX -.-> MT
    MV(["MV cameras x18"])
    MX -.-> MV
    classDef edge fill:#0b7285,stroke:#083f4d,color:#fff;
    class MX edge;
```
