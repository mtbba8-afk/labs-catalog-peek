# shopify-catalog-peek

Read any Shopify store's public catalog from the command line. One Python file, no dependencies.

Most Shopify stores publish their live products at `/products.json`. This tool pages through that feed and gives you a clean CSV or Markdown table:

| column | what it is |
|---|---|
| title, vendor, product_type | as the store lists them |
| min_price, max_price | across all variants |
| on_sale | `yes` if any variant shows a compare-at price above its price |
| variants | number of variants |
| created_at, published_at | dates from the feed (sort by `newest` to see what the store just added) |
| url | the product page |

## Use

```bash
python3 catalog_peek.py allbirds.com --format md --max 50
python3 catalog_peek.py some-store.myshopify.com -o catalog.csv
python3 catalog_peek.py shop.example.com --sort price
```

Options: `--format csv|md`, `--sort newest|price|title`, `--max N` (default 1000), `--delay SECONDS` between pages (default 1.0), `-o FILE`.

Python 3.9 or newer. Nothing to install.

## What it can't tell you

- **Sales.** Shopify doesn't publish them, so this tool doesn't guess.
- **Stores that turned the feed off.** You'll get an HTTP 403 or 404 and a plain error message.
- **Unpublished or hidden products.** Only what the store publishes appears.

Be polite: keep the delay on, and don't hammer a store.

## Where it came from

This is the catalog reader from Kit 01: Product Spy by [Tounkara Labs](https://tounkaralabs.com/), released on its own. The full kit adds Meta Ad Library search and ranks product ideas with a local model on your own computer. It's a one-time purchase.

## License

MIT. See [LICENSE](LICENSE).

Built by Tounkara Group.
