from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder

from app.algorithms.benchmark_data import _MISSING_VALUES

_CSV_NA_VALUES = sorted(
    {
        token
        for value in _MISSING_VALUES
        if value
        for token in (value, value.upper(), value.capitalize())
    }
)


class DatasetProcessor:
    """Load, transform and persist a reproducible preprocessing pipeline."""

    @staticmethod
    def load_frame(
        file_path: str,
        *,
        encoding: str,
        delimiter: str,
        has_header: bool,
    ) -> pd.DataFrame:
        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(f"Dataset file not found: {path}")

        if not delimiter:
            raise ValueError("Dataset delimiter must not be empty")

        header = 0 if has_header else None

        frame = pd.read_csv(
            path,
            encoding=encoding,
            sep=delimiter,
            header=header,
            na_values=_CSV_NA_VALUES,
            keep_default_na=True,
        )

        if not has_header:
            frame.columns = [
                f"column_{index}"
                for index in range(len(frame.columns))
            ]

        frame.columns = [
            str(column).strip()
            for column in frame.columns
        ]

        if frame.columns.duplicated().any():
            duplicates = frame.columns[
                frame.columns.duplicated()
            ].tolist()

            raise ValueError(
                f"Dataset contains duplicate column names: {duplicates}"
            )

        if frame.empty:
            raise ValueError("Dataset contains no data rows")

        if len(frame.columns) == 0:
            raise ValueError("Dataset contains no columns")

        return frame

    @staticmethod
    def feature_metadata(
        frame: pd.DataFrame,
    ) -> list[dict[str, Any]]:
        result = []

        for name in frame.columns:
            series = frame[name]

            numeric = pd.api.types.is_numeric_dtype(series)

            if not numeric:
                non_null = series.dropna()

                if not non_null.empty:
                    converted = pd.to_numeric(
                        non_null,
                        errors="coerce",
                    )
                    numeric = bool(converted.notna().all())

            result.append(
                {
                    "name": str(name),
                    "data_type": (
                        "numeric" if numeric else "categorical"
                    ),
                    "missing_count": int(series.isna().sum()),
                    "unique_count": int(series.nunique(dropna=True)),
                    "is_numeric": bool(numeric),
                }
            )

        return result

    @staticmethod
    def _looks_numeric(series: pd.Series) -> bool:
        non_null = series.dropna()

        if non_null.empty:
            return False

        converted = pd.to_numeric(
            non_null,
            errors="coerce",
        )

        return bool(converted.notna().all())

    @staticmethod
    def _numeric_cast(
        frame: pd.DataFrame,
        columns: list[str],
    ) -> pd.DataFrame:
        result = frame.copy()

        for column in columns:
            result[column] = pd.to_numeric(
                result[column],
                errors="coerce",
            )

        return result

    @staticmethod
    def _make_imputer(
        strategy: str,
        fill_value: Any,
        *,
        categorical: bool,
    ) -> SimpleImputer:
        if strategy == "constant":
            default_value = "missing" if categorical else 0

            return SimpleImputer(
                strategy="constant",
                fill_value=(
                    default_value
                    if fill_value is None
                    else fill_value
                ),
            )

        if strategy == "drop":
            # Rows using this strategy are removed before fitting.
            # The imputer remains as a defensive fallback.
            fallback = "most_frequent" if categorical else "median"

            return SimpleImputer(strategy=fallback)

        return SimpleImputer(strategy=strategy)

    def fit_transform(
        self,
        frame: pd.DataFrame,
        config: dict,
        output_path: Path,
        pipeline_path: Path,
    ) -> tuple[pd.DataFrame, dict]:
        selected = list(config.get("selected_features") or [])
        excluded = set(config.get("excluded_features") or [])

        if not selected:
            raise ValueError("At least one feature must be selected")

        if len(selected) != len(set(selected)):
            raise ValueError("Selected features must be unique")

        missing_columns = sorted(set(selected) - set(frame.columns))

        if missing_columns:
            raise ValueError(
                f"Selected features no longer exist: {missing_columns}"
            )

        overlap = set(selected) & excluded

        if overlap:
            raise ValueError(
                "A feature cannot be both selected and excluded: "
                f"{sorted(overlap)}"
            )

        work = frame.loc[:, selected].copy()

        numeric_columns = [
            column
            for column in selected
            if (
                pd.api.types.is_numeric_dtype(work[column])
                or self._looks_numeric(work[column])
            )
        ]

        categorical_columns = [
            column
            for column in selected
            if column not in numeric_columns
        ]

        work = self._numeric_cast(work, numeric_columns)

        warnings: list[str] = []
        outlier_config = config.get("outlier_strategy") or {}
        outlier_params = outlier_config.get("parameters") or {}
        outlier_method = str(
            outlier_config.get("method", "NONE")
        ).upper()
        outlier_action = str(
            outlier_config.get("action")
            or outlier_params.get("action", "clip")
        ).lower()

        outliers_handled = 0

        # ----------------------------------------------------
        # Outlier handling: IQR
        # ----------------------------------------------------
        if outlier_method == "IQR":
            parameters = outlier_params
            factor = float(
                parameters.get(
                    "factor",
                    parameters.get(
                        "threshold",
                        parameters.get("multiplier", 1.5),
                    ),
                )
            )

            if factor <= 0:
                raise ValueError("IQR factor must be greater than 0")

            if outlier_action not in {"clip", "remove"}:
                raise ValueError(
                    "IQR action must be either 'clip' or 'remove'"
                )

            row_mask = pd.Series(
                True,
                index=work.index,
            )

            for column in numeric_columns:
                values = work[column].dropna()

                if values.empty:
                    continue

                q1 = values.quantile(0.25)
                q3 = values.quantile(0.75)
                spread = q3 - q1

                lower_bound = q1 - factor * spread
                upper_bound = q3 + factor * spread

                outlier_mask = (
                    work[column].notna()
                    & (
                        (work[column] < lower_bound)
                        | (work[column] > upper_bound)
                    )
                )

                outliers_handled += int(outlier_mask.sum())

                if outlier_action == "clip":
                    work[column] = work[column].clip(
                        lower=lower_bound,
                        upper=upper_bound,
                    )
                else:
                    row_mask &= ~outlier_mask

            if outlier_action == "remove":
                work = work.loc[row_mask].copy()

        # ----------------------------------------------------
        # Missing value handling
        # ----------------------------------------------------
        missing_config = config.get("missing_value_strategy") or {}

        numeric_strategy = missing_config.get(
            "numeric",
            "median",
        )
        categorical_strategy = missing_config.get(
            "categorical",
            "most_frequent",
        )
        fill_value = missing_config.get("fill_value")

        if numeric_strategy == "drop":
            work = work.dropna(subset=numeric_columns)

        if categorical_strategy == "drop":
            work = work.dropna(subset=categorical_columns)

        if work.empty:
            raise ValueError(
                "No rows remain after applying outlier and missing-value rules"
            )

        # sklearn's most_frequent/median cannot infer a statistic
        # from a column containing only missing values.
        for column in numeric_columns:
            if work[column].isna().all():
                warnings.append(
                    f"Numeric feature '{column}' contains only missing values; "
                    "constant value 0 was used."
                )
                work[column] = work[column].fillna(0)

        for column in categorical_columns:
            if work[column].isna().all():
                warnings.append(
                    f"Categorical feature '{column}' contains only missing values; "
                    "constant value 'missing' was used."
                )
                work[column] = work[column].fillna("missing")

        transformers = []

        # ----------------------------------------------------
        # Numeric pipeline
        # ----------------------------------------------------
        scaling_config = config.get("scaling") or {
            "method": config.get("normalization_method", "MIN_MAX"),
            "feature_range": [0, 1],
        }

        scaling_method = str(
            scaling_config.get(
                "method",
                config.get("normalization_method", "MIN_MAX"),
            )
        ).upper()

        if numeric_columns:
            numeric_imputer = self._make_imputer(
                numeric_strategy,
                fill_value,
                categorical=False,
            )

            numeric_steps = [
                ("imputer", numeric_imputer),
            ]

            if scaling_method == "MIN_MAX":
                feature_range = scaling_config.get(
                    "feature_range",
                    [0, 1],
                )

                if len(feature_range) != 2:
                    raise ValueError(
                        "feature_range must contain exactly two values"
                    )

                if feature_range[0] >= feature_range[1]:
                    raise ValueError(
                        "feature_range minimum must be less than maximum"
                    )

                numeric_steps.append(
                    (
                        "scaler",
                        MinMaxScaler(
                            feature_range=tuple(feature_range)
                        ),
                    )
                )
            elif scaling_method != "NONE":
                raise ValueError(
                    f"Unsupported scaling method: {scaling_method}"
                )

            transformers.append(
                (
                    "numeric",
                    Pipeline(steps=numeric_steps),
                    numeric_columns,
                )
            )

        # ----------------------------------------------------
        # Categorical pipeline
        # ----------------------------------------------------
        encoding_config = config.get("categorical_encoding") or "ONE_HOT"

        if isinstance(encoding_config, dict):
            encoding_method = encoding_config.get("method", "ONE_HOT")
        else:
            encoding_method = encoding_config

        if categorical_columns:
            if str(encoding_method).upper() != "ONE_HOT":
                raise ValueError(
                    f"Unsupported categorical encoding: {encoding_method}"
                )

            categorical_imputer = self._make_imputer(
                categorical_strategy,
                fill_value,
                categorical=True,
            )

            categorical_pipeline = Pipeline(
                steps=[
                    ("imputer", categorical_imputer),
                    (
                        "encoder",
                        OneHotEncoder(
                            handle_unknown="ignore",
                            sparse_output=False,
                        ),
                    ),
                ]
            )

            transformers.append(
                (
                    "categorical",
                    categorical_pipeline,
                    categorical_columns,
                )
            )

        if not transformers:
            raise ValueError(
                "No usable features remain after feature selection"
            )

        transformer = ColumnTransformer(
            transformers=transformers,
            remainder="drop",
            verbose_feature_names_out=False,
        )

        transformed_values = transformer.fit_transform(work)

        feature_names = [
            str(name)
            for name in transformer.get_feature_names_out()
        ]

        processed = pd.DataFrame(
            transformed_values,
            columns=feature_names,
            index=work.index,
        ).reset_index(drop=True)

        if processed.empty:
            raise ValueError("Preprocessing produced an empty dataset")

        output_path = Path(output_path)
        pipeline_path = Path(pipeline_path)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        pipeline_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        processed.to_csv(
            output_path,
            index=False,
        )

        joblib.dump(
            {
                "transformer": transformer,
                "selected_features": selected,
                "feature_names": feature_names,
                "config": config,
            },
            pipeline_path,
        )

        summary = {
            "missing_values_handled": int(
                frame[selected].isna().sum().sum()
            ),
            "outliers_handled": int(outliers_handled),
            "categorical_features_encoded": len(categorical_columns),
            "numerical_features_normalized": (
                len(numeric_columns)
                if scaling_method == "MIN_MAX"
                else 0
            ),
            "removed_features": sorted(excluded),
            "warnings": warnings,
            "input_rows": int(len(frame)),
            "output_rows": int(len(processed)),
            "input_features": len(selected),
            "output_features": len(feature_names),
            "feature_names": feature_names,
            "row_indices": [
                int(index) if isinstance(index, (int,)) else str(index)
                for index in work.index.tolist()
            ],
        }

        return processed, summary
