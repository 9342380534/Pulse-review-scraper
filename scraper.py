import argparse
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import json
import sys


def parse_arguments():
    parser = argparse.ArgumentParser(description="Scrape reviews from G2 or Capterra")
    parser.add_argument("--company", required=True, help="Company name")
    parser.add_argument("--start_date", required=True, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end_date", required=True, help="End date (YYYY-MM-DD)")
    parser.add_argument("--source", required=True, choices=["g2", "capterra"], help="Review source")
    return parser.parse_args()


def validate_dates(start_date, end_date):
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        if start > end:
            raise ValueError("Start date is after end date")
        return start, end
    except ValueError as e:
        print(f"Date error: {e}")
        sys.exit(1)


def fetch_g2_reviews(company, start_date, end_date):
    reviews = []

    base_url = f"https://www.g2.com/products/{company.lower().replace(' ', '-')}/reviews"
    print(f"Fetching reviews from: {base_url}")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.g2.com/"
    }

    try:
        response = requests.get(base_url, headers=headers, timeout=10)
        if response.status_code != 200:
            print("Failed to fetch G2 reviews page")
            return reviews

        # NOTE: G2 content is often dynamic, so this may return 0 reviews
        soup = BeautifulSoup(response.text, "html.parser")
        review_blocks = soup.find_all("div", class_="paper")

        for block in review_blocks:
            title_tag = block.find("h3")
            title = title_tag.text.strip() if title_tag else "No title"

            text_tag = block.find("p")
            review_text = text_tag.text.strip() if text_tag else "No review text"

            date_tag = block.find("time")
            if not date_tag or not date_tag.has_attr("datetime"):
                continue

            review_date = datetime.strptime(date_tag["datetime"][:10], "%Y-%m-%d")

            if not (start_date <= review_date <= end_date):
                continue

            reviews.append({
                "title": title,
                "review": review_text,
                "date": review_date.strftime("%Y-%m-%d"),
                "source": "G2"
            })

    except Exception as e:
        print(f"Error while scraping G2: {e}")

    return reviews


def fetch_capterra_reviews(company, start_date, end_date):
    reviews = []

    base_url = "https://www.capterra.com/p/141417/Chargebee/reviews/"
    print(f"Fetching reviews from: {base_url}")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Accept-Language": "en-US,en;q=0.9"
    }

    try:
        response = requests.get(base_url, headers=headers, timeout=10)
        if response.status_code != 200:
            print("Failed to fetch Capterra reviews page")
            return reviews

        soup = BeautifulSoup(response.text, "html.parser")
        review_blocks = soup.find_all("div", attrs={"data-test-id": "review-card"})

        for block in review_blocks:
            title_tag = block.find("h3")
            title = title_tag.text.strip() if title_tag else "No title"

            text_tag = block.find("p")
            review_text = text_tag.text.strip() if text_tag else "No review text"

            date_tag = block.find("time")
            if not date_tag or not date_tag.has_attr("datetime"):
                continue

            review_date = datetime.strptime(date_tag["datetime"][:10], "%Y-%m-%d")

            if not (start_date <= review_date <= end_date):
                continue

            reviews.append({
                "title": title,
                "review": review_text,
                "date": review_date.strftime("%Y-%m-%d"),
                "source": "Capterra"
            })

    except Exception as e:
        print(f"Error while scraping Capterra: {e}")

    return reviews


def main():
    args = parse_arguments()
    start_date, end_date = validate_dates(args.start_date, args.end_date)

    if args.source == "g2":
        reviews = fetch_g2_reviews(args.company, start_date, end_date)
    elif args.source == "capterra":
        reviews = fetch_capterra_reviews(args.company, start_date, end_date)
    else:
        reviews = []

    if not reviews:
        print("No reviews found. This may be due to site restrictions or dynamic content.")

    output_file = f"reviews_{args.company}_{args.source}.json"

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(reviews, f, indent=2)

    print(f"\nTotal reviews collected: {len(reviews)}")
    print(f"Saved to {output_file}")


if __name__ == "__main__":
    main()

