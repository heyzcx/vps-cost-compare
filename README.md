# vps-cost-compare

Compare VPS plans on a like-for-like basis. Annual flash-sale prices and
monthly prices are hard to eyeball against each other; this tool normalises
every plan to an **effective monthly price** (setup fees amortised over the
billing period), derives unit costs (**$/vCPU**, **$/GiB RAM**, **$/TiB
transfer**), and ranks plans by a value score (resources per dollar, weighted
toward CPU and RAM).

Zero dependencies — Python 3.9+ standard library only.

## Install

No install needed. Clone the repo and run the script, or copy
`vps_cost_compare.py` anywhere:

```bash
git clone https://github.com/heyzcx/vps-cost-compare.git
cd vps-cost-compare
```

## Usage

Pass plans on the command line as
`name:price[:months[:vcpu[:ram_gb[:disk_gb[:transfer_tb]]]]]` (price is the
total for the whole billing period):

```bash
python3 vps_cost_compare.py \
  --plan flash-annual:36.90:12:1:1:20:1 \
  --plan monthly-basic:4.99:1:1:1:25:1 \
  --plan premium:11.90:1:1:0.75:10:0.5
```

```
#  Plan                      Eff./mo   Yearly   $/vCPU    $/GiB    $/TiB   Score
--------------------------------------------------------------------------------
1  flash-annual                $3.07   $36.90    $3.07    $3.07    $3.07    1.79
2  monthly-basic               $4.99   $59.88    $4.99    $4.99    $4.99    1.15
3  premium                    $11.90  $142.80   $11.90   $15.87   $23.80    0.36

Best value: flash-annual at $3.07/mo effective ($36.90/yr), score 1.79.
```

Filter to a yearly budget (handy when hunting sub-$60/yr deals):

```bash
python3 vps_cost_compare.py --max-yearly 60 --plan a:36.90:12:1:1:20:1 --plan b:11.90:1:1:1:10:1
```

Or keep plans in a JSON file (supports a `setup_fee` field too):

```json
[
  {"name": "flash-annual", "price": 36.90, "months": 12, "vcpu": 1,
   "ram_gb": 1, "disk_gb": 20, "transfer_tb": 1},
  {"name": "with-setup", "price": 48, "months": 12, "setup_fee": 12,
   "vcpu": 2, "ram_gb": 2, "disk_gb": 40, "transfer_tb": 2}
]
```

```bash
python3 vps_cost_compare.py --file plans.json
```

## Tests

```bash
python3 -m unittest -v
```

## Notes

- The value score weights vCPU and RAM at 2.0, transfer (TiB/mo) at 0.5 and
  disk (GiB) at 0.05, divided by effective monthly cost. It is a sorting
  aid, not a benchmark — network quality, location and line optimisation
  still matter more than raw specs for many use cases.
- Missing resources show `-` for that unit cost and add nothing to the score.
