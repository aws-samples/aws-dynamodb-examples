// A simple script to enable point-in-time recovery (PITR) on a DynamoDB table.
// Once PITR is on, you can restore the table to any second in the last 35 days
// (or the recovery period you set) with RestoreTableToPointInTime.

const { DynamoDBClient, UpdateContinuousBackupsCommand } = require('@aws-sdk/client-dynamodb');

const REGION = "us-west-2";
const TableName = "Music"; // Substitute your table name

async function enablePointInTimeRecovery() {
    const client = new DynamoDBClient({ region: REGION });
    try {
        return await client.send(
            new UpdateContinuousBackupsCommand({
                TableName: TableName,
                PointInTimeRecoverySpecification: {
                    PointInTimeRecoveryEnabled: true, // set to false to turn PITR off
                },
            })
        );
    } catch (err) {
        console.error(err);
    }
}

enablePointInTimeRecovery()
    .then((data) => console.log(data))
    .catch((error) => console.log("An error occurred while enabling point-in-time recovery:" + ' ' + error.message));
