```mermaid
flowchart TB
    WAN(("WAN / SD-WAN"))
    MX["WH1-EDGE<br/>MX75"]
    WAN --> MX
    %% branch: MX is the L3 gateway
    WH1_ACC_1["WH1-ACC-1<br/>MS130-48X x2<br/>MDF"]
    MX --> WH1_ACC_1
    WH1_ACC_2["WH1-ACC-2<br/>MS120-8LP x1<br/>DOCK"]
    MX --> WH1_ACC_2
    AP(["Wireless: 26 AP (CW/MR)"])
    MX -.-> AP
    MT(["MT sensors x36"])
    MX -.-> MT
    MV(["MV cameras x32"])
    MX -.-> MV
    classDef edge fill:#0b7285,stroke:#083f4d,color:#fff;
    class MX edge;
```
