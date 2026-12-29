import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from services.analytics_service import get_sales_data


MINIMUM_CUSTOMERS = 8
MAXIMUM_CLUSTERS = 4


def calculate_rfm(reference_date=None):

    df = get_sales_data()

    if df.empty:
        return {
            "success": False,
            "status": "no_data",
            "message": "No customer sales data is available.",
            "customers": []
        }

    # Keep one record per customer per order.
    orders = df.drop_duplicates(
        subset=["customer_key", "order_number"]
    ).copy()

    orders = orders.dropna(
        subset=["customer_key", "created_at"]
    )

    if orders.empty:
        return {
            "success": False,
            "status": "no_valid_orders",
            "message": "No valid customer orders were found.",
            "customers": []
        }

    # Calculate the reference date.
    if reference_date is None:
        reference_date = (
            orders["created_at"].max().normalize()
            + pd.Timedelta(days=1)
        )
    else:
        reference_date = pd.Timestamp(reference_date)

        if reference_date.tzinfo is None:
            reference_date = reference_date.tz_localize("UTC")
        else:
            reference_date = reference_date.tz_convert("UTC")

    # Build RFM metrics.
    rfm = (
        orders.groupby("customer_key")
        .agg(
            customer_name=("customer_name", "first"),
            recency=("created_at", lambda dates: (
                reference_date - dates.max()
            ).days),
            frequency=("order_number", "nunique"),
            monetary=("total_amount", "sum")
        )
        .reset_index()
    )

    rfm["recency"] = rfm["recency"].clip(lower=0)
    rfm["frequency"] = rfm["frequency"].astype(int)
    rfm["monetary"] = pd.to_numeric(
        rfm["monetary"],
        errors="coerce"
    ).fillna(0)

    # Calculate RFM scores from 1 to 5.
    customer_count = len(rfm)

    if customer_count > 1:

        rfm["R_score"] = (
            (1 - rfm["recency"].rank(pct=True, method="average"))
            * 4 + 1
        ).round().astype(int)

        rfm["F_score"] = (
            rfm["frequency"].rank(pct=True, method="average")
            * 4 + 1
        ).round().astype(int)

        rfm["M_score"] = (
            rfm["monetary"].rank(pct=True, method="average")
            * 4 + 1
        ).round().astype(int)

    else:
        rfm["R_score"] = 3
        rfm["F_score"] = 3
        rfm["M_score"] = 3

    rfm["RFM_score"] = (
        rfm["R_score"].astype(str)
        + rfm["F_score"].astype(str)
        + rfm["M_score"].astype(str)
    )

    return {
        "success": True,
        "status": "success",
        "message": "RFM analysis completed successfully.",
        "total_customers": customer_count,
        "customers": rfm.to_dict("records")
    }


def perform_customer_segmentation():

    rfm_result = calculate_rfm()

    if not rfm_result["success"]:
        return rfm_result

    rfm = pd.DataFrame(rfm_result["customers"])

    customer_count = len(rfm)

    # Check whether enough real customer data exists.
    if customer_count < MINIMUM_CUSTOMERS:
        return {
            "success": True,
            "status": "insufficient_data",
            "message": (
                "More customer purchase records are required "
                "for meaningful K-Means segmentation."
            ),
            "total_customers": customer_count,
            "minimum_customers": MINIMUM_CUSTOMERS,
            "customers": rfm.to_dict("records"),
            "segments": [],
            "model_trained": False
        }

    feature_columns = [
        "recency",
        "frequency",
        "monetary"
    ]

    features = rfm[feature_columns].copy()

    if len(features.drop_duplicates()) < 2:
        return {
            "success": True,
            "status": "insufficient_variation",
            "message": (
                "Customers need different purchasing patterns "
                "for meaningful segmentation."
            ),
            "total_customers": customer_count,
            "customers": rfm.to_dict("records"),
            "segments": [],
            "model_trained": False
        }

    # Scale RFM values before clustering.
    scaler = StandardScaler()
    scaled_features = scaler.fit_transform(features)

    # Choose a safe number of clusters.
    unique_profiles = len(features.drop_duplicates())

    cluster_count = min(
        MAXIMUM_CLUSTERS,
        customer_count,
        unique_profiles
    )

    # Train K-Means.
    model = KMeans(
        n_clusters=cluster_count,
        random_state=42,
        n_init=10
    )

    rfm["cluster"] = model.fit_predict(scaled_features)

    # Give clusters understandable business labels.
    centroids = pd.DataFrame(
        scaler.inverse_transform(model.cluster_centers_),
        columns=feature_columns
    )

    centroids["business_score"] = (
        -centroids["recency"].rank(pct=True)
        + centroids["frequency"].rank(pct=True)
        + centroids["monetary"].rank(pct=True)
    )

    ranked_clusters = (
        centroids["business_score"]
        .sort_values(ascending=False)
        .index.tolist()
    )

    segment_names = [
        "High-Value Customers",
        "Regular Customers",
        "Occasional Customers",
        "Needs Attention"
    ]

    cluster_labels = {
        cluster_id: segment_names[index]
        for index, cluster_id in enumerate(ranked_clusters)
    }

    rfm["segment"] = rfm["cluster"].map(cluster_labels)

    # Generate segment-level business insights.
    segments = (
        rfm.groupby("segment")
        .agg(
            customer_count=("customer_key", "count"),
            average_recency=("recency", "mean"),
            average_frequency=("frequency", "mean"),
            average_monetary=("monetary", "mean"),
            total_revenue=("monetary", "sum")
        )
        .reset_index()
    )

    segments = segments.round(2)

    return {
        "success": True,
        "status": "model_ready",
        "message": "Customer segmentation completed successfully.",
        "total_customers": customer_count,
        "number_of_clusters": cluster_count,
        "model_trained": True,
        "customers": rfm.to_dict("records"),
        "segments": segments.to_dict("records")
    }