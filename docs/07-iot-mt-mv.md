# 07 — IoT sensors (MT) & cameras (MV)

The sensor and camera estate is where the "full Meraki stack" claim is earned.
Both families ride the isolated VLANs from [security](06-security.md) (MT on 50,
MV on 60) and report to the Dashboard, so environmental and physical-security
telemetry lands in the same place as the network health data.

## MT environmental sensors

130 sensors, weighted toward the datacenters and the warehouse where
environmental risk is real:

| Model | Measures | Primary placement |
|---|---|---|
| `MT10` | Temperature/humidity | DC hot/cold aisles, comms rooms, cold storage |
| `MT11` | Probe temperature | Warehouse racking / cold chain |
| `MT12` | Water leak | Under-floor, CRAC, sprinkler/loading zones |
| `MT14` | Indoor air quality | Offices |
| `MT15` | CO / environment | Comms rooms |
| `MT20` | Door / open-close | DC cages, wiring closets, dock & man-doors |
| `MT30` | Automation button | DR runbook triggers, warehouse andon/call |
| `MT40` | Smart power controller | PDU legs, conveyor power monitoring |

The datacenters lead with temperature, leak, and power sensing (the failure
modes that take a hall down); the warehouse adds cold-chain probes, dense
door-position sensing, and conveyor power. Sensor alerts drive the same
webhook/alerting path as network events — a hot aisle or a wet floor pages the
same on-call as a downed uplink.

## MV cameras

120 cameras spanning interior 4K, fisheye, and outdoor domes:

| Model | Type | Primary placement |
|---|---|---|
| `MV13` | Interior 4K | Cage/hall aisles, office interiors, warehouse pick faces |
| `MV22X` | Varifocal | Branch entrances |
| `MV32` | Fisheye | Lobbies, warehouse floor overview |
| `MV52` / `MV63X` | Telephoto / edge-analytics | Perimeter, parking |
| `MV72X` | Outdoor dome | Warehouse yard, dock, building exterior |
| `MV93` | Mini | Corridors, tight interiors |
| `MV02` | Compact | Warehouse interior fill |

Cameras use on-device storage with **cloud archive** on the high-value
datacenter entrances, and **edge analytics** (people/vehicle detection, motion
search) on the perimeter models so review is fast and bandwidth stays low —
video is pulled on demand rather than streamed continuously to a central NVR.

## Why it belongs in the network design

Putting MT and MV on the same cloud-managed platform as the MX/MS/wireless is
the actual enterprise value: one dashboard, one alerting pipeline, one identity
and segmentation model. The camera and sensor VLANs are provisioned and isolated
by the same intent-driven pipeline as everything else, so a new site inherits
the correct physical-security posture on day one instead of as a follow-up
project.

Continue with [operations](09-operations.md).
