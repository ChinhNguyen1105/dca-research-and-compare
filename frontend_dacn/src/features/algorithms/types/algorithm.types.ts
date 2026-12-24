export interface AlgorithmSummary {
  algorithm_code: string;
  code?: string;
  name: string;
  category?: string;
  description?: string;
}

export interface AlgorithmDocumentation {
  algorithm_code?: string;
  code?: string;
  algorithm_name?: string;
  name?: string;
  description?: string;
  overview?: string;
  objective_function?: string;
  key_properties?: string[];
  references?: string[];
  implementation_notes?: string;
}

export interface ObjectiveComponent {
  symbol: string;
  formula: string;
  meaning: string;
}

export interface ObjectiveAdditionalMetric {
  name: string;
  formula: string;
  meaning: string;
}

export interface ObjectiveFunctionDoc {
  algorithm_code?: string;
  code?: string;
  name?: string;
  formula?: string;
  formula_text?: string;
  components?: ObjectiveComponent[];
  additional_metrics?: ObjectiveAdditionalMetric[];
  dc_decomposition?: {
    g_component: string;
    h_component: string;
  };
  explanation?: string;
}

export interface UpdateProcessStep {
  step: number;
  title: string;
  formula?: string;
  description: string;
}

export interface UpdateProcessDoc {
  algorithm_code?: string;
  code?: string;
  steps: Array<string | UpdateProcessStep>;
  stopping_criteria?: string[];
}

export interface AlgorithmParameterSpec {
  name: string;
  type: string;
  required?: boolean;
  default_value: string | number | boolean | null;
  min_value?: number | null;
  max_value?: number | null;
  exclusive_minimum?: boolean;
  constraints?: string;
  description: string;
}

export interface AlgorithmParametersPayload {
  algorithm_code: string;
  parameters: AlgorithmParameterSpec[];
}
