# LifeLine Supplies: how it works (simple version)

## The idea in one minute
After a flood, a warehouse holds food, water and medicine. Relief camps need them.
This website is like an online shop: the warehouse is the shop, the relief camps are the customers.

**Warehouse manager** keeps the stock list, then approves or rejects the requests that come in.
**Relief camp** looks at what is available, asks for what it needs, and watches the request move along.
**Individual or family** can also register and request supplies in exactly the same way as a camp.

## The whole flow
1. Manager adds supplies (name, warehouse, quantity, expiry date).
2. A camp or an individual registers with just its name and city (the number of people is added later on its home page), logs in, sees the supplies, types a quantity and presses Request. Status: **Pending**.
3. Manager opens Requests and presses **Approve** (or Reject).
   Approving takes the quantity out of stock. If there isn't enough, the app says so.
4. Manager presses **Mark dispatched**, then **Mark delivered**.
5. The camp sees the steps light up: Pending, Approved, Dispatched, Delivered.

## The extras
- **Running low**: a supply at or below its low-stock level shows a red Low tag and is listed on the manager's home page.
- **Expiring soon**: supplies expiring within 30 days are listed on the manager's home page.
- **How much do we need?**: people x days x daily need per person. Example: 200 people x 2 litres x 1 day = 400 litres. It compares this with the warehouse stock and shows "Short by ..." or "Enough".

## The database (4 tables)
| Table | What it stores |
|---|---|
| Profile | each user's role: manager, relief camp or individual/family |
| Item | a supply: name, warehouse, quantity, low level, daily need, expiry date |
| Centre | a relief camp: name, city, number of people |
| SupplyRequest | one centre, one item, a quantity, a status |

## The files (all the code is in the `relief` folder)
| File | Job |
|---|---|
| models.py | the 4 tables above |
| forms.py | the registration and add-supply forms, and the "Enter the ..." messages |
| views.py | what happens on each page |
| urls.py | which web address opens which page |
| templates/ | the HTML pages |

## MoSCoW
| Group | Features in this project |
|---|---|
| Must | register and login, two roles, stock list, add stock, camp registration, requests, approve or reject, status tracking |
| Should | low-stock alerts, expiry alerts, need calculator |
| Could (not built here) | charts, reports, map |
| Won't | AI, live GPS, automatic warehouse choice, route planning |

## Questions you may be asked
- **How do the two roles stay separate?** Each user has a role. A small function (`role_required`) in views.py sends a camp user away from manager pages and the other way round.
- **When does stock go down?** When the manager approves. Rejecting does nothing to stock.
- **Why can't a camp ask for more than is available?** The app compares the quantity with the stock before saving the request, and checks again at approval.
- **How are passwords kept safe?** Django stores them as hashes, never as plain text.
- **Why Django?** It gives login, forms, the database and security built in, so the code stays short.

## Pictures
Each supply shows a picture (water bottle, biscuit packet, rice sack and so on). The picture is chosen from words in the supply's name; anything else gets a box icon.
