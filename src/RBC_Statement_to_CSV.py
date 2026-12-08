import re
import pandas as pd
from pdfminer.high_level import extract_text


def extract_description_amount_pairs(text):
    """Split statement text into (preceding_text, dollar_amount_str) pairs."""
    amount_pattern = re.compile(r"-?\$\d*,?\d+\.\d{2}")
    amounts = amount_pattern.findall(text)

    remaining_text = text
    pairs = []
    for amount_str in amounts:
        before_amount, remaining_text = remaining_text.split(amount_str, 1)
        pairs.append((before_amount, amount_str))

    return pairs


def classify_item(item):
    """Classify a (raw_description, amount_str) pair as a transaction or account summary field."""
    raw_desc, amount_str = item

    # Transactions typically contain a 23-digit identifier; strip text before/after it as needed.
    id_match = re.search(r"\d{23}", raw_desc)
    if id_match:
        tx_id = id_match.group(0)
        desc_before_id = raw_desc.split(tx_id)[0]
        if len(desc_before_id) > 50:
            cleaned_desc = desc_before_id.split("DATEDATE")[1]
            return [cleaned_desc, amount_str, True]
        return [desc_before_id, amount_str, True]

    # Handle non-ID transaction entries (insurance, fees, interest, statement report markers).
    if (
        raw_desc[10:] == "BALANCEPROTECTORPREMIUM"
        or raw_desc[10:] == "PROVINCIALTAX"
        or raw_desc.find("ANNUALFEE") >= 0
    ):
        return [raw_desc, amount_str, True]
    elif raw_desc.find("FIRSTREPORT") >= 0:
        return [raw_desc[0:21], amount_str, True]
    elif raw_desc.find("CASHADVANCEINTEREST") >= 0 or raw_desc.find("PURCHASEINTEREST") >= 0:
        return [raw_desc, amount_str, True]
    elif raw_desc.endswith("BALANCEPROTECTORPREMIUM"):
        idx = raw_desc.find("BALANCEPROTECTORPREMIUM")
        return [raw_desc[idx - 10 :], amount_str, True]

    # Normalize known account summary labels.
    elif raw_desc in ("NEWBALANCE", "ClosingAccountBalance", "CREDITBALANCE"):
        return ["ClosingBalance", amount_str, False]
    elif raw_desc in ("PREVIOUSACCOUNTBALANCE", "PREVIOUSSTATEMENTBALANCE"):
        return ["PreviousBalance", amount_str, False]
    elif raw_desc == "":
        return ["MinimumPayment", amount_str, False]

    # Short descriptions are treated as summary fields; longer ones map to known balance labels.
    elif len(raw_desc) < 21:
        return [raw_desc, amount_str, False]
    elif raw_desc.find("Creditlimit") >= 0:
        return ["CreditLimit", amount_str, False]
    elif raw_desc.find("Remaining") >= 0:
        return ["RemainingBalance", amount_str, False]
    else:
        return [raw_desc, amount_str, False]


def parse_cad_amount(amount_str):
    """Convert a CAD currency string (e.g., '$1,234.56' or '-$50.00') to a float."""
    sign_or_prefix, _, digits_part = amount_str.partition("$")
    cleaned_number = "".join(digits_part.split(","))

    if sign_or_prefix == "":
        return float(cleaned_number)
    elif sign_or_prefix == "-":
        return -1.0 * float(cleaned_number)
    else:
        raise ValueError(f"Unexpected currency prefix in amount: {amount_str}")


def parse_statement_pdf(pdf_path):
    """Extract parsed transactions and account summary items from a single statement PDF."""
    raw_text = extract_text(pdf_path)
    raw_pairs = extract_description_amount_pairs(raw_text)
    classified_items = [classify_item(pair) for pair in raw_pairs]

    transactions = []
    account_items = []
    for desc, amount_str, is_transaction in classified_items:
        numeric_amount = parse_cad_amount(amount_str)
        if is_transaction:
            # Leading 10 characters encode dates/prefixes (first 5 and next 5 chars), followed by description.
            transactions.append([desc[10:], numeric_amount, desc[0:5], desc[5:10]])
        else:
            account_items.append([desc, numeric_amount])

    return transactions, account_items


def build_account_summary(account_items):
    """Filter redundant long labels and build a clean dictionary of account summary values."""
    long_items = []
    short_items = []
    for item in account_items:
        if len(item[0]) > 20:
            long_items.append(item)
        else:
            short_items.append(item)

    # Discard long entries whose dollar amount already matches a short summary item.
    for long_item in long_items:
        has_matching_amount = any(long_item[1] == short_item[1] for short_item in short_items)
        if not has_matching_amount:
            if long_item[0] == "SUBTOTALOFMONTHLYACTIVITY":
                continue
            raise RuntimeError(f"Unlabeled account item encountered:\n{long_item}")

    account_summary = {}
    for label, value in short_items:
        account_summary[label] = value

    return account_summary


def print_parsed_statement(transactions, account_summary):
    """Print parsed transactions and account summary fields to stdout."""
    print("TRANSACTIONS")
    for tx in transactions:
        print(tx)
    print("ACCOUNT SUMMARY")
    for key, value in account_summary.items():
        print(key, value)


def verify_balance_consistency(account_summary, transactions):
    """Verify that net transaction flow matches the change between previous and closing balances."""
    total_payments = 0.0
    total_purchases = 0.0

    for tx in transactions:
        amount = tx[1]
        if amount > 0:
            total_purchases += amount
        else:
            total_payments -= amount

    balance_delta = account_summary["ClosingBalance"] - account_summary["PreviousBalance"]
    net_activity = total_purchases - total_payments

    if abs(balance_delta - net_activity) < 0.005:
        print("All transactions have been accounted for")
    else:
        raise RuntimeError("Potentially missed a transaction")


def process_statement(pdf_path, output_directory):
    """Parse a statement PDF, validate balances, and write transactions and summary CSVs."""
    print(pdf_path)
    transactions, account_items = parse_statement_pdf(pdf_path)
    account_summary = build_account_summary(account_items)
    verify_balance_consistency(account_summary, transactions)

    transactions_df = pd.DataFrame(transactions)
    summary_series = pd.Series(account_summary, name="amount")

    statement_date = re.search(r"\d{4}-\d{2}-\d{2}", str(pdf_path)).group(0)
    transactions_df.to_csv(f"{output_directory}/CC_{statement_date}.csv")
    summary_series.to_csv(f"{output_directory}/CCdata_{statement_date}.csv")

    return transactions_df, summary_series
