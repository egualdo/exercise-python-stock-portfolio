

import asyncio
import aiohttp  # type: ignore

class Stock:
    """
    Represents a stock with a ticker symbol and current price.
    Fetches real-time price data from public API using async requests.
    """
    def __init__(self, ticker: str):
        self.ticker = ticker
        self._current_price = None
    
    async def fetch_price_async(self):
        """
        Fetches the current stock price from Yahoo Finance public API using async HTTP request.
        """
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{self.ticker}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        data = await response.json()
                        # Extract the current price from the response
                        result = data.get('chart', {}).get('result', [])
                        if result and len(result) > 0:
                            meta = result[0].get('meta', {})
                            # Try different price fields
                            current_price = (
                                meta.get('regularMarketPrice') or
                                meta.get('previousClose') or
                                meta.get('chartPreviousClose', 0)
                            )
                            if current_price and current_price > 0:
                                self._current_price = round(float(current_price), 2)
                                return self._current_price
                    
                    raise ValueError(f"Unable to fetch price for {self.ticker} from API")
        
        except asyncio.TimeoutError:
            raise Exception(f"Request timeout while fetching price for {self.ticker}")
        except Exception as e:
            raise Exception(f"Error fetching price for {self.ticker}: {str(e)}")
    
    def current_price(self) -> float:
        """
        Returns the current price of the stock.
        Note: This method should be called after fetch_price_async() has been executed.
        """
        if self._current_price is None:
            raise ValueError(f"Price not fetched yet for {self.ticker}. Call fetch_price_async() first.")
        return self._current_price
    
    def __repr__(self):
        return f"Stock('{self.ticker}')"

class Portfolio:
    """
    Manages a collection of stocks with target allocations and provides
    rebalancing functionality to align current holdings with target allocations.
    """
    
    def __init__(self):
        self.allocations = {}  # {Stock: target_allocation_percentage}
        self.holdings = {}     # {Stock: number_of_shares}
    
    def add_stock(self, stock: Stock, target_allocation: float, shares: int = 0):
        """
        Add a stock to the portfolio with target allocation and initial shares.
        
        Args:
            stock: Stock object to add
            target_allocation: Target percentage (0.0 to 1.0) for this stock
            shares: Initial number of shares (default: 0)
        """
        if not 0 <= target_allocation <= 1:
            raise ValueError("Target allocation must be between 0 and 1")
        
        self.allocations[stock] = target_allocation
        self.holdings[stock] = shares
    
    def current_value(self) -> float:
        """
        Calculate the total current value of the portfolio.
        
        Returns:
            Total portfolio value in dollars
        """
        total = 0.0
        for stock, shares in self.holdings.items():
            total += shares * stock.current_price()
        return total
    
    def current_allocations(self) -> dict:
        """
        Calculate current allocation percentages for each stock.
        
        Returns:
            Dictionary mapping stocks to their current allocation percentages
        """
        total_value = self.current_value()
        if total_value == 0:
            return {stock: 0.0 for stock in self.holdings.keys()}
        
        current_allocs = {}
        for stock, shares in self.holdings.items():
            stock_value = shares * stock.current_price()
            current_allocs[stock] = stock_value / total_value
        
        return current_allocs
    
    def rebalance(self) -> dict:
        """
        Calculate rebalancing actions needed to match target allocations.
        
        Returns:
            Dictionary with 'buy' and 'sell' recommendations:
            {
                'buy': {Stock: number_of_shares_to_buy},
                'sell': {Stock: number_of_shares_to_sell}
            }
        """
        total_value = self.current_value()
        rebalance_actions = {'buy': {}, 'sell': {}}
        
        for stock, target_alloc in self.allocations.items():
            current_shares = self.holdings[stock]
            current_price = stock.current_price()
            
            # Calculate target value and target shares for this stock
            target_value = total_value * target_alloc
            target_shares = target_value / current_price
            
            # Calculate the difference
            shares_difference = target_shares - current_shares
            
            # Round to whole shares (you can't buy fractional shares in this model)
            shares_difference = round(shares_difference)
            
            # Determine if we need to buy or sell
            if shares_difference > 0:
                rebalance_actions['buy'][stock] = shares_difference
            elif shares_difference < 0:
                rebalance_actions['sell'][stock] = abs(shares_difference)
            # If shares_difference == 0, no action needed
        
        return rebalance_actions
    
    def print_portfolio_status(self):
        """Print current portfolio status and allocation details."""
        total_value = self.current_value()
        current_allocs = self.current_allocations()
        
        print(f"Portfolio Total Value: ${total_value:,.2f}")
        print("\nCurrent Holdings:")
        print("-" * 60)
        for stock, shares in self.holdings.items():
            current_price = stock.current_price()
            current_value = shares * current_price
            current_alloc = current_allocs[stock]
            target_alloc = self.allocations[stock]
            
            print(f"{stock.ticker:6} | {shares:6} shares | "
                  f"${current_price:7.2f} | "
                  f"${current_value:9.2f} | "
                  f"Current: {current_alloc:6.1%} | "
                  f"Target: {target_alloc:6.1%}")

# Example usage and demonstration
async def main():
    # Create stocks
    meta = Stock("META")
    appl = Stock("AAPL")
    
    # Fetch prices asynchronously for all stocks
    print("Fetching stock prices from Yahoo Finance API...")
    await asyncio.gather(
        meta.fetch_price_async(),
        appl.fetch_price_async()
    )
    print("Prices fetched successfully!\n")
    
    # Create portfolio with target allocations
    portfolio = Portfolio()
    portfolio.add_stock(meta, target_allocation=0.4, shares=10)  # 40% META
    portfolio.add_stock(appl, target_allocation=0.6, shares=15)  # 60% AAPL
    
    # Print initial status
    print("Initial Portfolio Status:")
    portfolio.print_portfolio_status()
    
    # Check rebalancing needs
    rebalance_actions = portfolio.rebalance()
    
    print("\nRebalancing Actions Needed:")
    print("-" * 40)
    if rebalance_actions['buy']:
        print("BUY:")
        for stock, shares in rebalance_actions['buy'].items():
            print(f"  {stock.ticker}: {shares} shares")
    
    if rebalance_actions['sell']:
        print("SELL:")
        for stock, shares in rebalance_actions['sell'].items():
            print(f"  {stock.ticker}: {shares} shares")
    
    if not rebalance_actions['buy'] and not rebalance_actions['sell']:
        print("Portfolio is already balanced!")

if __name__ == "__main__":
    asyncio.run(main())
