using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Amazon;
using Amazon.DynamoDBv2;
using Amazon.DynamoDBv2.Model;

namespace DotnetSamples.WorkingWithQueries
{
    public class QueryCount
    {
        public static async Task CountDbClientExampleAsync()
        {
            try
            {
                var client = new AmazonDynamoDBClient(RegionEndpoint.USEast1);
                var request = new QueryRequest
                {
                    TableName="MyTableName",
                    KeyConditionExpression="PK = :pk AND begins_with(SK, :sk)",
                    ExpressionAttributeValues = new Dictionary<string, AttributeValue>
                    {
                        { ":pk", new AttributeValue { S="Customer1" } },
                        { ":sk", new AttributeValue { S="ORDER|"} }
                    }
                };

                int totalScannedCount = 0;
                int totalCount = 0;
                Dictionary<string, AttributeValue> lastEvaluatedKey = null;

                do
                {
                    if (lastEvaluatedKey != null)
                    {
                        request.ExclusiveStartKey = lastEvaluatedKey;
                    }

                    var response = await client.QueryAsync(request);
                    totalScannedCount += response.ScannedCount;
                    totalCount += response.Count;
                    lastEvaluatedKey = response.LastEvaluatedKey;

                } while (lastEvaluatedKey != null && lastEvaluatedKey.Count > 0);
                
                Console.WriteLine($"The query has scanned {totalScannedCount} items and returned ${totalCount} items in total");
            }
            catch(Exception ex)
            {
                Console.Error.WriteLine(ex.Message);
            }
        }
    }
}