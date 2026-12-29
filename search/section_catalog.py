"""Verified publisher sections that teach frequently requested concepts."""

import re
from urllib.parse import quote

from words import plain

_CME = "https://www.cmegroup.com"
_PRIMER = _CME + "/content/dam/cmegroup/education/files/options-on-futures-brochure.pdf"
_AZURE = "https://learn.microsoft.com/en-us/azure/architecture/"
_OPENSTAX = "https://openstax.org/books/anatomy-and-physiology/pages/"
_SIA_INTRO = "https://www.semiconductors.org/dza4ep7j490hywp8tfdm6ryfbvse/"
_SEC_FILINGS = "https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins/how-read"
_D2L = "https://en-v2.d2l.ai/"
_FINRA = "https://www.finra.org/investors/investing/investment-products/bonds"
_BONDS = r"bonds?|fixed income|sovereign debt|frontier market debt"
_WORLD = r"world models?|model based reinforcement learning"

# Open textbook chapters indexed by a specific skill in the lesson.
_ML_CHAPTERS = (
    (r"mean squared error|squared errors?|squared loss|prediction error|average sample loss|average loss|loss penalty|minimiz\w* the loss", "Linear Regression", "chapter_linear-regression/linear-regression.html", "Use its squared-error example to distinguish an individual error from a loss aggregated across samples."),
    (r"cross entropy|softmax|negative log likelihood|classification loss", "Softmax Regression", "chapter_linear-classification/softmax-regression.html", "Find the cross-entropy discussion. Connect a target class with the probability assigned to it."),
    (r"local minim\w*|saddle|non convex|loss landscape|convergence", "Optimization and Deep Learning", "chapter_optimization/optimization-intro.html", "Use the examples of optimization difficulties to distinguish a stationary point from a minimum."),
    (r"gradient descent|learning rate|weight update|partial derivative|gradient points|gradient step|against the loss gradient", "Gradient Descent", "chapter_optimization/gd.html", "Follow the update rule and trace what changes when the step size changes."),
    (r"momentum", "Momentum", "chapter_optimization/momentum.html", "Distinguish the accumulated update from the gradient of the current step."),
    (r"activation function|relu|sigmoid|bias term|hidden layers?|single neuron", "Multilayer Perceptrons", "chapter_multilayer-perceptrons/mlp.html", "Find the architecture and activation subsections. Follow how a layer transforms an input."),
    (r"backpropagation|backward propagation|backward flow|weight derivatives?|weight gradients?|output delta|chain rule", "Forward Propagation, Backward Propagation, and Computational Graphs", "chapter_multilayer-perceptrons/backprop.html", "Trace which quantities are calculated on the forward pass and how the gradient passes back through the graph."),
    (r"vanishing|exploding gradients|gradient stability", "Numerical Stability and Initialization", "chapter_multilayer-perceptrons/numerical-stability-and-init.html", "Look for the repeated factors that shrink or amplify a gradient."),
    (r"overfitting|underfitting|generalization|validation sets?|cross validation|validation loss|memoriz\w*", "Generalization", "chapter_linear-regression/generalization.html", "Compare training error with error on held-out data before interpreting model quality."),
    (r"dropout|omit hidden|drop hidden|randomly omit", "Dropout", "chapter_multilayer-perceptrons/dropout.html", "Compare what happens to activations during training and evaluation."),
    (r"weight decay|l2 regularization|penalty strengths|regularization strength", "Weight Decay", "chapter_linear-regression/weight-decay.html", "Trace where the regularization term enters the objective and update."),
    (r"feature maps?|convolution\w*|kernel|filters?|receptive field", "Convolutions for Images", "chapter_convolutional-neural-networks/conv-layer.html", "Follow a filter across the input and check what each output entry represents."),
    (r"shallow network|hierarchical features?|hierarchical feature extraction|fully connected layers", "From Fully Connected Layers to Convolutions", "chapter_convolutional-neural-networks/why-conv.html", "Compare fully connected connections with locality and shared weights in the convolutional example."),
    (r"padding|stride|output shape", "Padding and Stride", "chapter_convolutional-neural-networks/padding-and-strides.html", "Compare how padding and stride change the output shape in the worked examples."),
    (r"image tensors?|input channels?|output channels?|channel depth", "Multiple Input and Multiple Output Channels", "chapter_convolutional-neural-networks/channels.html", "Trace the dimensions of the input, kernels, and output feature maps."),
    (r"pooling", "Pooling", "chapter_convolutional-neural-networks/pooling.html", "Follow how pooling summarizes each window and changes its shape."),
    (r"lenet|flatten|simple cnn|convolutional network", "Convolutional Neural Networks (LeNet)", "chapter_convolutional-neural-networks/lenet.html", "Trace the example architecture from input through its layers to classification."),
    (r"transposed convolution|upsample", "Transposed Convolution", "chapter_computer-vision/transposed-conv.html", "Follow the worked shape example before applying the operation to another input."),
    (r"batch norm\w*|batch normalization", "Batch Normalization", "chapter_convolutional-modern/batch-norm.html", "Distinguish what the layer calculates during training from what it uses during inference."),
    (r"recurrent network|hidden state|sequence state|rnn", "Recurrent Neural Networks", "chapter_recurrent-neural-networks/rnn.html", "Trace a hidden state from one sequence step to the next."),
    (r"backpropagation through time|recurrent gradients", "Backpropagation Through Time", "chapter_recurrent-neural-networks/bptt.html", "Follow the unrolled graph and identify what is shared across time steps."),
    (r"lstm|memory cell|forget gate|input gate|output gate|cell state", "Long Short-Term Memory (LSTM)", "chapter_recurrent-modern/lstm.html", "Trace the cell state and identify the role of each gate in the diagram."),
    (r"teacher forcing|previous word|sequence to sequence", "Sequence-to-Sequence Learning for Machine Translation", "chapter_recurrent-modern/seq2seq.html", "Find the training and prediction examples and compare where the decoder’s previous input comes from."),
)

# Each condition identifies a teachable subtopic, not just a publisher or a broad course category.
_REFERENCES = (
    (r"python.*binary search|binary search.*python", r"middle index|middle element|midpoint|halve the search|sorted array|sorted list|binary search",
     "Runestone Academy", "Problem Solving with Algorithms and Data Structures", "5.4. The Binary Search",
     "https://runestone.academy/ns/books/published/pythonds3/SortSearch/TheBinarySearch.html#the-binary-search",
     "Trace the middle item in Figure 3, then follow the updates to the two boundaries in Listing 3."),
    (_WORLD, r"imagined rollouts?|imagination loop|learning from imagination", "Hafner et al. · arXiv",
     "Dream to Control: Learning Behaviors by Latent Imagination", "Algorithm 1 · Dreamer",
     "https://arxiv.org/pdf/1912.01603#page=3", "Trace the inner loop of Algorithm 1 and distinguish simulated states from observations collected in the environment."),
    (_WORLD, r"rollout divergence|one step and multi step|prediction quality|evaluating a trained world model",
     "scikit-learn documentation", "Mean squared error", "Examples",
     "https://scikit-learn.org/stable/modules/generated/sklearn.metrics.mean_squared_error.html#sklearn.metrics.mean_squared_error",
     "Use the worked examples to check how to compare a prediction with an observed value. Apply the same calculation separately at each prediction horizon."),
    (_WORLD, r"pytorch autoencoders|variational autoencoder|vae encoder", "David Ha and Jürgen Schmidhuber",
     "World Models", "VAE (V) Model", "https://worldmodels.github.io/#:~:text=VAE%20%28V%29%20Model",
     "Follow the diagram from an image observation to the compact representation used by the agent."),
    (r"numpy|probability|random sampling", r"random variables|probability distributions?|random sampling|arrays to probability",
     "NumPy documentation", "Random sampling", "Quick start", "https://numpy.org/doc/stable/reference/random/index.html#quick-start",
     "Follow the examples to see how a random generator draws a sample and produces an array."),
    (_BONDS, r"issuer types|instrument types|government bonds|corporate bonds|bond types", "FINRA", "Bonds",
     "International and Emerging Markets Bonds", _FINRA,
     "Compare the issuer and currency in this section with the corporate bond description earlier on the page."),
    (_BONDS, r"currency risk|devaluation risk|local currency|hard currency|currency yield gap", "FINRA", "Bonds", "Currency Risk", _FINRA,
     "Identify how the currency of a payment can affect its value when translated into another currency."),
    (_BONDS, r"duration sensitivity|duration risk|modified duration|shift yields|scenario tests with duration", "FINRA",
     "Duration and interest rate changes", "How Duration Risk Affects Price",
     "https://syndication.finra.org/content/duration-what-interest-rate-hike-could-do-your-bond-portfolio",
     "Read the numerical example and identify how duration changes the estimated price response to a rate change."),
    (_BONDS, r"benchmark comparison|yield difference|risk free benchmark|sovereign spread|spread over|yield spread|compare bond to benchmark",
     "Wikipedia", "Yield spread", "Introduction", "https://en.wikipedia.org/wiki/Yield_spread#mw-content-text",
     "Use the opening definition to identify the two yields in a spread and check the units used for the difference."),
    (_BONDS, r"sovereign spreads|embi|index moves|bond indices", "International Monetary Fund",
     "Peer Pressure: How Relative Debt Drives Emerging Market Sovereign Spreads", "Key findings",
     "https://www.imf.org/en/publications/wp/issues/2026/06/05/peer-pressure-how-relative-debt-drives-emerging-market-sovereign-spreads-576591",
     "Identify the relationship between relative debt and sovereign spreads reported for the countries in this study."),
    (_BONDS, r"treasury yield|sourcing the underlying data|data sources|record data|free public databases",
     "U.S. Treasury", "Daily Treasury Rates", "Selected Treasury rates",
     "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve",
     "Locate the date, maturity column and units for a Treasury rate. Record the source and observation date alongside it."),
    (_BONDS, r"by hand|bond pricing|discounted cash|hand calculated|verify the model|market quotes|quote[ds]? market data",
     "TreasuryDirect", "Understanding Pricing and Interest Rates", "Bonds and Notes",
     "https://treasurydirect.gov/marketable-securities/understanding-pricing/",
     "Use the examples for bonds and notes to check the relationship between a quoted price, yield and coupon rate."),
    (r"frontier markets?|market classification", r"market tiers|frontier markets|classification criteria|market accessibility",
     "MSCI", "Market Classification", "MSCI Market Classification Framework",
     "https://www.msci.com/indexes/index-resources/market-classification",
     "Check the three criteria in MSCI’s equity market framework and distinguish its scope from a classification of fixed income markets."),
    (r"debt|macroeconomics|fiscal balance", r"debt sustainability|sustainability judgment|macro fundamentals|debt to gdp",
     "International Monetary Fund", "What is Debt Sustainability?", "When debt is sustainable",
     "https://www.imf.org/en/publications/fandd/issues/2020/09/what-is-debt-sustainability-basics",
     "Identify the conditions that affect whether debt can be serviced and why one ratio gives an incomplete picture."),
    (r"reproducib\w*|research reporting", r"reproducible|full package|research note|project outputs",
     "The Turing Way", "Getting Started Checklist", "Outputs",
     "https://book.the-turing-way.org/project-design/pd-overview/pd-checklist/#outputs",
     "Use the outputs checklist to identify which files and supporting documentation another person would need to review the project."),
    (r"wire rope|rope manufacture|rope production", r"strand\w*|rope core|iwrc|rope lay|rope parts|construction", "Unirope", "Wire Rope is a Machine",
     "Wire Rope is a Machine", "https://www.unirope.com/wire-rope-machine/", "Use the component diagram and lay illustrations to distinguish wires, strands, and the core."),
    (r"wire rope|rope manufacture|rope production", r"stranding|closing|preforming|pre forming", "Remer", "Steel Wire Rope Production Stages",
     "Closing", "https://www.remer.it/production-stages", "Compare Stranding and Closing. Identify the difference between making a strand and assembling strands around a core."),
    (r"wire rope|rope manufacture|rope production", r"wire rod|wire drawing|wire grades|galvaniz\w*|lubrication", "Remer", "Steel Wire Rope Production Stages",
     "Wire drawing", "https://www.remer.it/production-stages", "Follow the change from wire rod to wire and note where the manufacturer discusses surface protection."),
    (r"wire rope|rope manufacture|rope production", r"rope diameter|measure diameter|lay length|breaking load|construction specification", "Unirope", "Foreword, Measuring the Rope Diameter",
     "Measuring the rope diameter", "https://www.unirope.com/foreword-measuring-rope-diameter/", "Use the diagram to identify where rope diameter is measured. Compare that dimension with the other dimensions in the lesson."),
    (r"system design|software architecture|distributed systems|design validation", r"cache|caching|invalidation|eviction", "Microsoft Learn", "Cache-Aside Pattern",
     "Solution", _AZURE + "patterns/cache-aside#solution", "Trace a cache miss and an update in the diagram. Compare the ordering with the cache in your own example."),
    (r"system design|software architecture|distributed systems|design validation", r"schema|data stor\w*|relational|key value|wide column", "Microsoft Learn", "Understand Data Models",
     "Classification overview", _AZURE + "data-guide/technology-choices/understand-data-store-models#classification-overview",
     "Compare data models by workload and query needs before choosing one in the exercise."),
    (r"system design|software architecture|distributed systems|design validation", r"architecture|trade offs|scal\w*|end to end|failure|design principles", "Microsoft Learn", "Architecture Styles",
     "Architecture styles", _AZURE + "guide/architecture-styles/", "Compare the stated trade-offs and pick the constraints that matter for the exercise."),
    (r"neuron\w*|neural networks?|nervous system|neuroscience", r"action potential|refractory period|graded potential|membrane potential|axon", "OpenStax", "The Action Potential",
     "Propagation of the Action Potential", _OPENSTAX + "12-4-the-action-potential", "Follow the signal along the axon, and note how inactivation and the refractory period affect propagation."),
    (r"neuron\w*|neural networks?|nervous system|neuroscience", r"synap\w*|neurotransmitter|excitatory|inhibitory", "OpenStax", "Communication Between Neurons",
     "Synapses", _OPENSTAX + "12-5-communication-between-neurons", "Locate the synapse example and observe what changes in the receiving cell."),
    (r"neural networks?|machine learning|artificial neuron", r"hidden layer|feedforward|xor|weights|perceptron|backpropagation", "scikit-learn documentation", "Neural Network Models (Supervised)",
     "Multi-layer Perceptron", "https://scikit-learn.org/stable/modules/neural_networks_supervised.html#multi-layer-perceptron", "Use the network diagram to trace inputs, weighted connections and hidden layers."),
    (r"neural networks?|artificial neuron", r"analogy|biological and artificial neurons", "scikit-learn documentation", "Neural Network Models (Supervised)",
     "Multi-layer Perceptron", "https://scikit-learn.org/stable/modules/neural_networks_supervised.html#multi-layer-perceptron", "Use the diagram for the artificial model. Compare its inputs and connections with the biology covered in the lesson."),
    (r"machine learning|neural networks?|classification", r"hinge loss", "scikit-learn documentation", "hinge_loss",
     "hinge_loss", "https://scikit-learn.org/stable/modules/generated/sklearn.metrics.hinge_loss.html#sklearn.metrics.hinge_loss", "Use the definition to connect the margin with the loss."),
    (r"machine learning|neural networks?|classification", r"partition data|training and validation sets|split data", "scikit-learn documentation", "train_test_split",
     "train_test_split", "https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.train_test_split.html#sklearn.model_selection.train_test_split", "Follow how the example splits observations and keeps their labels aligned."),
    (r"machine learning|neural networks?|classification", r"early stopping|validation accuracy no longer increases", "scikit-learn documentation", "MLPClassifier",
     "early_stopping", "https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPClassifier.html", "Find early_stopping and validation_fraction. Observe which held-out score controls stopping."),
    (r"machine learning|neural networks?|classification", r"confusion matrix", "scikit-learn documentation", "confusion_matrix",
     "confusion_matrix", "https://scikit-learn.org/stable/modules/generated/sklearn.metrics.confusion_matrix.html#sklearn.metrics.confusion_matrix", "Trace example predictions into the actual-versus-predicted count table."),
    (r"semiconductor\w*|chip makers?", r"value chain|fabless|foundr\w*|idm|equipment makers", "Semiconductor Industry Association", "Introduction to Semiconductors",
     "Primer on the Industry Ecosystem", _SIA_INTRO, "Use the comparison table to distinguish design, manufacturing and supplier roles."),
    (r"semiconductor\w*|chip makers?", r"end markets?|demand drivers|addressable market|end market data|chip demand", "Semiconductor Industry Association", "Introduction to Semiconductors",
     "What are the end-uses of semiconductors?", _SIA_INTRO, "Use the market categories as a starting point. Look for separate evidence for any size or growth estimate."),
    (r"semiconductor\w*|chip makers?|memory industry", r"chip cycle|industry cyclicality|memory downturn|inventory to sales|cycle indicators", "Micron · SEC EDGAR", "Micron 2023 Form 10-K",
     "Results of Operations", "https://www.sec.gov/Archives/edgar/data/723125/000072312523000067/a2023q410-kcopyforarsfiling.pdf#page=47",
     "Use the 2023 results as a historical case. Identify what Micron reported about prices, shipments, and inventory."),
    (r"semiconductor\w*", r"device families|device types|identify the main semiconductor devices", "Semiconductor Industry Association", "What are Semiconductors?",
     "Types of semiconductors", "https://www.semiconductors.org/semiconductors-101/what-are-semiconductors/",
     "Open the types section and distinguish discrete devices and optoelectronics before comparing their performance metrics."),
    (r"semiconductor\w*|investment research|financial statements", r"financial statement|filings?|research note|segment revenue|risks?|evidence", "U.S. Securities and Exchange Commission", "How to Read a 10-K/10-Q",
     "Part II", _SEC_FILINGS, "Use Items 7 and 8 to find management’s explanation and reported financial statements. Distinguish the filing from your own interpretation."),
    (r"semiconductor\w*|investment research|cyclical valuation", r"valuation|earnings multiples?|cyclical earnings", "Aswath Damodaran · NYU Stern", "Commodity Companies: Value Drivers",
     "Normalized Earnings", "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/littlebook/commodityvaluedrivers.htm", "Study the methods for handling cyclical earnings as an academic example. State which assumptions would need separate evidence in the lesson."),
    (r"stock options|options trading|vertical spreads?", r"vertical spreads?|bull call spreads?|spread versus single option", "Options Industry Council", "Bull Call Spread (Debit Call Spread)",
     "Summary", "https://www.optionseducation.org/strategies/all-strategies/bull-call-spread-debit-call-spread",
     "Use the hypothetical payoff diagram to compare the two positions and identify what limits the payoff."),
)


def _cme(title, section, url, focus):
    return {"title": title, "section": section, "url": url, "focus": focus,
            "publisher": "CME Group", "kind": "official", "language": "en"}


def verified_section(topic, task):
    """Find a known section only when the subject and the requested skill both match."""
    topic, task = plain(f"{topic} {task}"), plain(task)
    if not re.search(r"\bfutures\b", topic):
        return _matched_reference(topic, task)
    gold = bool(re.search(r"\bgold\b", topic)) and not re.search(r"\b(?:micro gold|mini gold|one ounce gold|1 ounce gold)\b", topic)
    options = bool(re.search(r"\b(?:options?|calls?|puts?)\b", task))
    option_spec = _cme("Gold Option Contract Specs", "Contract Unit and Minimum Price Fluctuation",
                       _CME + "/markets/metals/precious/gold/specs/options",
                       "For the simulated exercise, use the exchange’s contract unit to distinguish a per-ounce quote from the amount per contract.")
    if options and re.search(r"\b(?:premiums?|strikes?|payoffs?|break even|breakeven)\b", task):
        break_even = _cme("Options on Futures: The Basics", "Call and put break-even examples", _PRIMER + "#page=9",
                          "Compare how the strike and the premium interact at expiration in the examples, before fees.")
        if gold:
            break_even["related_readings"] = [option_spec]
        return break_even
    if options and re.search(r"\b(?:choos\w*|decid\w*|compar\w*|risks?|costs?|instrument)\b", task):
        return _cme("Options on Futures: The Basics", "Exercise price, underlying futures, and premium", _PRIMER + "#page=6",
                    "Compare what an option contract specifies with the underlying futures contract in a hypothetical example.")
    if re.search(r"\b(?:margin|settlement|mark to market|daily gains|double counting|daily updates)\b", task):
        return _cme("Position and Risk Management", "Daily mark-to-market example",
                    _CME + "/education/courses/things-to-know-before-trading-cme-futures/position-and-risk-management",
                    "Trace daily settlement changes in the example table. Distinguish the account balance from the value represented by the contract.")
    if gold and re.search(r"\b(?:contract size|notional|tick value|contract unit|price quote|price quotation)\b", task):
        return option_spec if options else _cme(
            "Gold Futures Contract Specs", "Contract Unit and Price Quotation", _CME + "/markets/metals/precious/gold/specs",
            "Read the quotation units, contract unit and minimum price fluctuation before using the simulated numbers.")
    return _matched_reference(topic, task)


def _matched_reference(topic, task):
    matched = []
    ml = ((r"neural networks?|machine learning|deep learning|multilayer perceptrons?", pattern, "Dive into Deep Learning", title, title, _D2L + path, focus)
          for pattern, title, path, focus in _ML_CHAPTERS)
    for domain, pattern, publisher, title, section, url, focus in (*_REFERENCES, *ml):
        if not re.search(rf"\b(?:{domain})\b", topic):
            continue
        terms = set(re.findall(rf"\b(?:{pattern})\b", task))
        if not terms:
            continue
        jump = url if "#" in url or publisher == "Dive into Deep Learning" else url + "#:~:text=" + quote(section, safe="").replace("-", "%2D")
        matched.append((sum(len(term.split()) for term in terms),
                        {"title": title, "section": section, "url": jump, "focus": focus,
                         "publisher": publisher, "kind": _kind(publisher), "language": "en"}))
    if not matched:
        return None
    primary, *related = [citation for _, citation in sorted(matched, key=lambda entry: -entry[0])[:3]]
    if related:
        primary["related_readings"] = related
    return primary


def _kind(publisher):
    if publisher == "Wikipedia":
        return "reference"
    if "arXiv" in publisher or publisher == "David Ha and Jürgen Schmidhuber":
        return "research"
    if publisher in {"The Turing Way", "Dive into Deep Learning", "OpenStax", "Runestone Academy"}:
        return "book"
    return "official"
