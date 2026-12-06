-- Run against lh_northstar's SQL analytics endpoint after Gold publication.
-- Full-batch expected: 27,788 lines; 13,812 orders; revenue 5,263,723.24;
-- contribution 2,030,058.50. USD. Exact cents, not rounded chart labels.
SELECT COUNT_BIG(*) AS AcceptedLines, COUNT(DISTINCT OrderID) AS Orders,
       SUM(NetRevenue) AS NetRevenue, SUM(NetCOGS) AS NetCOGS,
       SUM(Freight) AS Freight, SUM(Contribution) AS Contribution
FROM dbo.factsales;

SELECT s.Region, c.Channel, COUNT(DISTINCT f.OrderID) AS Orders,
       SUM(f.NetRevenue) AS NetRevenue,
       SUM(f.Contribution) / NULLIF(SUM(f.NetRevenue),0) AS ContributionMargin
FROM dbo.factsales f
JOIN dbo.dimstore s ON s.StoreKey=f.StoreKey
JOIN dbo.dimchannel c ON c.ChannelKey=f.ChannelKey
WHERE f.DateKey BETWEEN 20260101 AND 20261130
GROUP BY s.Region,c.Channel;

-- Distinct order counts: a multi-line order must not count twice.
SELECT COUNT(DISTINCT CASE WHEN ShippedOrder=1 THEN OrderID END) AS ShippedOrders,
       COUNT(DISTINCT CASE WHEN ShippedOrder=1 AND LateOrder=1 THEN OrderID END) AS LateOrders
FROM dbo.factsales;
SELECT * FROM dbo.dataquality;
