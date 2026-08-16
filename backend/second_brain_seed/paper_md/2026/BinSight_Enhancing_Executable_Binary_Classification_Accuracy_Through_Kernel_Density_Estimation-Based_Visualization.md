<!-- image -->

Received 7 November 2025, accepted 29 January 2026, date of publication 6 February 2026, date of current version 11 February 2026.

Digital Object Identifier 10.1 109/ACCESS.2026.3661919

<!-- image -->

## BinSight: Enhancing Executable Binary Classification Accuracy Through Kernel Density Estimation-Based Visualization

JUN-SEOB KIM AND KI-WOONG PARK , (Member, IEEE)

Department of Information Security, Sejong University, Seoul, Republic of Korea

Corresponding author: Ki-Woong Park (woongbak@sejong.ac.kr)

This work was supported by the Future Challenge Defense Technology Research and Development Project hosted by the Agency for Defense Development Institute, in 2023, under Grant 9150921.

ABSTRACT Executable file analysis is a pivotal technology in the fields of cybersecurity and software engineering, with applications including malware detection, code similarity analysis, and vulnerability response. However, automatic analysis and classification techniques that reflect static structural information are essential to respond effectively to the proliferation of executable files in the absence of source code. In this context, deep learning approaches based on convolutional neural networks (CNNs) have received considerable academic attention. To apply CNNs in this domain, a common strategy involves converting executable files into images, with the conventional grayscale visualization serving as a popular baseline. Nonetheless, this grayscale-based method relies on a simple listing of byte values, which fails to fully reflect structural features. Furthermore, it is susceptible to learning superficial, layout-dependent textures (e.g., patterns in header regions) that are distinct from the executable's structural features. This vulnerability can lead to overestimated performance, especially when evaluating files produced by packers and packaging tools. In this study, we propose a new visualization method, kernel density estimation-based visualization for executable files (KDEBinViz), to overcome these limitations. Rather than mapping raw byte values directly to pixels, KDEBinViz converts various structural features-ranging from byte-derived sequences to control-flow-based features-into two-dimensional statistical density distribution images using KDE. This density-based representation is inherently more robust to the aforementioned layout-dependent textures, as it captures statistical properties independent of fixed byte locations. We validate this robustness using a rigorous, image similarity-based leakage-controlled evaluation protocol. Under this strict evaluation, KDEBinViz demonstrates a high level of classification performance on our code structure-based dataset of packers and packaging tools, achieving a 97.59% macro F1-score using the KDE-based basic blocksize representation. In sharp contrast, the baseline grayscale method's performance collapses to 24.90% macro F1-score, revealing a true performance gap of 72.69 percentage points. The proposed method also maintains a consistent improvement of 2.57 percentage points in macro F1-score on a general byte-based dataset (91.91% vs. 89.34%). The results illustrate that the proposed method learns robust structural features rather than layout-dependent patterns, thereby enhancing the structure recognition ability and generalization performance of CNN models.

INDEX TERMS Basic block feature extraction, binary feature extraction, convolutional neural network-compatible input representation, image-based malware classification, kernel density estimationbased visualization, static binary analysis.

## I. INTRODUCTION

Executable file analysis constitutes a pivotal component in cybersecurity and software engineering, encompassing

The associate editor coordinating the review of this manuscript and approving it for publication was Muhammad Sharif .

malware detection, vulnerability analysis, and code similarity comparisons. However, the majority of these are only available in binary form, which significantly restricts the analysis process because of the absence of high-level information such as source code. Furthermore, recent advancements within the open-source ecosystem have resulted in an escalation in code reuse, proliferation of malware variants, and development of artificial intelligence-based code generation technologies, leading to an increased size and complexity of executable files. Under such circumstances, manual analysis is inefficient in terms of time and cost, and it is difficult to ensure consistency and reliability owing to deviations in analyst experience. In recent years, there has been a significant increase in the number of studies conducted using artificial intelligence. A key factor in improving the classification performance of traditional machine and deep learning models, such as convolutional neural networks (CNNs), is the input data representation method, which effectively reflects the features of executable files [1], [2], [3].

The structural characteristics of an executable file extend beyond mere instruction combinations or byte-value translations, encompassing features such as code structure, execution flow, and data distribution. These characteristics vary depending on the function of the program and the environment in which it is created. This information can play a pivotal role in higher-level static analysis problems such as the detection of potential encryption and obfuscation, identification of packers and packaging tools, and analysis of code similarity.

The conventional methodology entails the extraction of features, including opcode n-grams and application programming interface (API) calls from executable files. These features are then vectorized, and machine learning classification models, such as support vector machines (SVMs) and random forests (RFs), are employed for analysis. However, it should be noted that these methods do not reflect the structural features of executable files, such as the control flow of code blocks, density variations, and the distribution of static data. It has been demonstrated that they possess fundamental limitations that result in the degradation of classification performance when the structural information is modified by obfuscation or packing [4], [5].

CNNs are a type of deep learning model that have been shown to be highly effective in the field of image classification [6]. They have gained significant attention as a means of overcoming the limitations of traditional approaches to executable file classification. For instance, a method that converts byte arrays extracted from executable files into grayscale images and classifies them using a CNN was proposed and utilized [7]. The initial study that proposed a grayscale image conversion method utilized a conventional machine learning model [8], but it was subsequently expanded to incorporate a CNN [7]. However, it has been noted that these methods merely convert byte values into pixels and visualize them, thus highlighting fundamental limitations in that they do not effectively reflect the intrinsic structural information of executable files and are vulnerable to code modifications [9], [10], [11], [12]. In particular, structural features such as the distribution of code and data, repetition patterns, density differences, and changes in entropy are not clearly represented in the images, and the lack of such information is a limiting factor for the classification performance.

<!-- image -->

In recent research, an alternative approach to executable classification has been investigated, namely the direct graphical modeling of the structure of an executable and its training with a graph neural network (GNN) [13], [14]. Although this approach can effectively represent the structural relationships within executable files, challenges remain, including model complexity and difficulties in applying it in large-scale environments [14].

Considering these challenges, we propose a novel visualization method, called KDEBinViz (kernel density estimation-based visualization for executable binaries), to address deficiencies in the representation and practicality of structural information in executable files. This approach leverages the strengths of CNNs to enhance the interpretation of structural information in these files. This technique extracts different levels of structural information from executable files as input sequences and converts them into images using KDE [15], which is a nonparametric density estimation technique. KDE is a nonparametric method that converts discrete values into a continuous probability density function, thereby visualizing areas of dense data or changes in the distribution of values as density patterns (e.g., brightness variations and specific texture shapes) in a two-dimensional image. To illustrate this point, consider the structural similarities between code blocks, such as differences in the distribution of byte values between code and data regions, or the repetition of similarly sized basic blocks. Such similarities may manifest as distinct density differences or clustering patterns in images. Contrary to the conventional approach of simple byte listing, the density and clustering patterns derived from the structural information are explicitly represented in the image. CNNs are effective in capturing local pattern features, thereby facilitating the learning of structural information from executable files, which in turn enhances the classification performance [16], [17].

The proposed visualization method is theoretically applicable to various executable file types from which feature sequences can be extracted, such as portable executable (PE), executable and linkable format (ELF), and Mach object file formats (Mach-O). In this study, experiments were conducted on PE-format executable files, the dominant format for Microsoft Windows, which is the most widely used desktop operating system. It has a well-developed set of tools for static analysis. The classification accuracy and scalability of the proposed method were verified by comparing them with those of existing grayscale image methods. The experimental results demonstrate that KDE-based visualization enhances IEEE AccesS'

<!-- image -->

classification precision by effectively capturing structural characteristics, thereby supporting the potential of this novel methodology and demonstrating improved classification accuracy of CNNs on the evaluated dataset.

Moreover, the enhanced classification accuracy attained by the proposed method is likely to engender tangible outcomes in security systems, leading to a reduction in false positives and false negatives. This, in turn, is expected to reduce analysis costs and increase detection rates. The accurate identification of the packer or packaging tool applied to an executable file is crucial for prioritizing analysis, establishing automatic unpacking policies, and linking to threat intelligence. The proposed method aims to enhance the effectiveness of security analysts by supporting this identification task in a fast and automated manner using structure-based classification.

The contributions of this study are as follows. First, we propose KDEBinViz, a novel visualization method that converts static structural information extracted from executable files using KDE into two-dimensional, densitybased images that are effective for CNN training. Second, the proposed technique clearly delineates dense areas, structural similarities, and alterations in code and data distributions as density patterns, thereby enhancing the capabilities of existing grayscale-based methods for expressing structural information. Third, experimentation on Windows PE-formatted executable files demonstrated the robustness of the proposed method under a rigorous, leakage-controlled protocol. On the challenging code structure-based dataset (Table 7), KDEBinViz achieved a 97.59% macro F1-score, a gap of 72.69 percentage points compared to the baseline grayscale method (24.90%). The method also showed a consistent improvement of 2.57 percentage points on the general byte-based dataset (91.91% vs. 89.34%, as shown in Table 6). Fourth, experimental evidence supports the effectiveness of the proposed method for executable classification tasks, including malware detection and packer/packagingtool identification, and the approach is potentially applicable to other static analysis scenarios such as open-source executable identification and code similarity comparisons.

The remainder of the study is organized as follows. Section II provides a review of the related literature, and Section III offers a detailed description of KDEBinViz, a novel visualization method. In Section IV, the experimental environment and methods are described. In Section V, the experimental results are analyzed to verify the effectiveness of the proposed method, following which a thorough examination of the limitations and extensions of the proposed method is presented along with future research directions. The final section concludes the study.

## II. RELATED WORK

Research on executable file classification based on static analysis has expanded in various directions with advances in machineand deep-learning techniques. In particular, to better reflect the structural features of executable files and improve classification performance, strategies such as changing how data are represented (e.g., image and structural information vectorization), learning the relationships themselves (e.g., graph-based learning), or improving model inputs (e.g., input optimization) have been employed [4], [5], [9], [18]. In this section, we methodically categorize these approaches and describe the features that distinguish our study.

## A. BYTE-BASED LOCAL FEATURE VISUALIZATION: GRAYSCALE, ENTROPY, SPECTRAL

Visualization-based static analysis commonly converts an executable's byte stream into a two-dimensional image and then applies a classifier. A canonical early instance is the 8-bit grayscale mapping of Nataraj et al. (Figure 1), which reshapes the byte stream and uses the resulting images with traditional machine-learning classifiers [8]. Building on this byte-based local-feature paradigm, subsequent studies devised related visual encodings-such as entropy maps [19] and spectral transforms (e.g., DCT magnitudes) [20]-and trained CNNs on these representations to improve classification accuracy; other designs organize PE-section information into visual channels [21].

FIGURE 1. Three byte-based visualizations of the same malware binary: (a) grayscale byte image; (b) spectral image (byte-bigram counts + 2D DCT); (c) Entropy image. All panels use a 256 × 256 output, fixed display settings, and nearest-neighbor resizing.

<!-- image -->

Converting byte values into pixels yields a compact twodimensional layout, but it is ultimately a reformatting of a one-dimensional byte stream: spatial adjacency in the image is determined by the folding rule rather than by program layout. Because each pixel encodes a single statistic or transform computed from a fixed-size portion of the stream (e.g., grayscale intensity, entropy, or spectral magnitude), the representation provides limited structural awareness and may fail to expose shifts between code and data regions, block boundaries, or control-flow relationships [9], [10], [11]. Moreover, the visual textures learned by CNNs can be altered by superficial edits--such as padding with meaningless bytes, rearranging resources, or inserting uniformly high-entropy segments introduced by packing/obfuscationwithout changing the program's semantics, which can degrade classifier reliability [11], [12].

Furthermore, these conventional byte-based visualizations are highly susceptible to visual data leakage. Superficial visual artifacts, such as the consistent code stubs or headers introduced by common packers and packaging tools, can create strong spurious correlations. This leakage may lead to artificially inflated or overestimated performance in studies lacking strict, similarity-based data splitting. Consequently, models trained on grayscale images may learn these superficial patterns rather than the executable's true structural logic, failing to generalize to unseen variants.

In practice, the choice of image width/height and the 1 D → 2 D folding heuristic (e.g., square reshape, file-sizedependent width) dictates which bytes become neighbors in the image; different heuristics can yield noticeably different textures for the same file, complicating crossfile comparisons. Likewise, normalization and resizing steps (e.g., clipping, histogram equalization, min-max scaling, interpolation to a fixed resolution) may introduce artifacts or attenuate subtle but semantically meaningful variations. Finally, when large packed or encrypted regions are present, entropy/spectral variants tend to be dominated by these high-entropy areas, potentially overshadowing low-entropy yet structurally informative regions elsewhere in the executable [9], [10], [11], [12]. More recently, several works have replaced CNN backbones with transformer-based or hybrid CNN-transformer architectures while still relying on image-based malware visualizations. Seneviratne et al. employ a self-supervised Vision Transformer to detect Android malware from visualization images, reporting competitive performance compared to conventional CNNs [22]. Belal and Sundaram introduce a global-local attentionbased Butterfly Vision Transformer that improves accuracy on benchmark visualization datasets such as Malimg and BIG2015 [23]. Cui et al. further propose HERL-ViT, a hybrid pyramid-style ViT with regional-local attention that enhances both accuracy and efficiency [24], and Bavishi and Modi design LeViT-MC, a DenseNet-LeViT hybrid that achieves state-of-the-art accuracy and fast inference on the MaleVis dataset [25]. These studies primarily focus on architectural improvements to the backbone model while keeping the underlying image representation largely unchanged. In contrast, our work targets the input representation by constructing KDE-based density images that encode rich structural information; such representations are in principle compatible not only with CNNs but also with transformer-based and hybrid backbones, and could be combined with them in future work.

## B. STRUCTURAL FEATURE EXTRACTION BASED ON STATIC ANALYSIS

Additionally, there is an ongoing research initiative focused on the extraction of structural features from executable files as numerical vectors to leverage these features for classification purposes. Examples of such metrics include opcode N-grams, API call sequences, and control flow graph (CFG)-based features [26]. These are vectorized and employed in a form compatible with traditional machine learning models (e.g., Support Vector Machine (SVM) and Random Forest (RF)).

However, although this vectorization approach has the advantage of computational efficiency, it suffers from the

<!-- image -->

TABLE 1. Comparison of static feature extraction methods.

fundamental problem of important connectivity between code blocks or spatial placement information in the program flow being inherently lost in the process of quantifying structural information, as listed in Table 1. This limitation affects the performance of the classification process when the executable structure is modified by obfuscation techniques such as code rearrangement or control flow changes, or by packing techniques such as code encryption [4], [5].

## C. GRAPH-BASED STRUCTURAL LEARNING WITH GNNs

To address the information loss observed in previous vectorbased approaches, GNN-based approaches that learn by directly modeling the internal structure of an executable file as a graph are gaining popularity. As shown in Figure 2, the call graph (CG) is represented as a node-edge structure.

FIGURE 2. Structural learning on call graphs using GCN, GAT, and GIN.

<!-- image -->

Subsequently, structural relationships are learned using a graph convolutional network (GCN), graph attention network (GAT), graph isomorphism network (GIN), and other related methods [13], [14]. Additionally, it integrates semantic information with structural relationships [27]. This approach offers the benefit of modeling high-dimensional relationships while preserving structural relationships such as execution flows more effectively than vectorization methods. However, it is limited in terms of practicality because of the high-performance variability depending on the choice of the GNN architecture and hyperparameter settings and the complexity of processing large-scale graphs [14].

## D. INPUT OPTIMIZATION FOR CNN-BASED MODELS

The prevailing techniques for converting byte arrays of executable files into grayscale images do not adequately represent the structural information of the executable files. To overcome this challenge, researchers have been diligently engaged in enhancing classification performance through optimization of CNN inputs. Because CNNs have demonstrated efficacy in learning local patterns in an input image through local filters [6], various optimization techniques have been proposed to ensure that the structural features of executable files, such as the control flow of code or distribution of data, are well represented in the input image.

<!-- image -->

Certain studies have employed a discrete cosine transform (DCT) to convert byte sequences into spectral images to exploit features in the frequency domain [20]. Other studies have sought to reflect the section distribution information of PE files in visual channels or structures [21]. Furthermore, other studies encoded various static features, including byte values, entropy, and API call information, into different images [16], [17]. In addition, a framework was presented to assist CNN models in automatically extracting effective features from visualized images [28]. Attention mechanisms have been developed to guide CNNs in prioritizing significant regions or features within an image [17]. Ensemble techniques have been proposed to enhance the accuracy of predictions by combining multiple CNN models rather than relying on a single model [29].

Despite extensive research on optimization techniques, numerous challenges persist. These include the degradation of classification performance when executable files are modified through obfuscation or packing techniques and the necessity of complex preprocessing for optimization.

## E. DIFFERENTIATION OF THIS WORK

As discussed in previous studies, existing approaches aim to deliver static features extracted from executable files to classification models. However, existing grayscale-based approaches are deficient in their representation of structural information and are vulnerable to executable file deformation [11]. Likewise, byte-based local visualizations such as per-window entropy images [19] and spectral transforms (e.g., byte-bigram + 2D DCT) [20] encode at most a single statistic per window or global frequency patterns; consequently, spatial adjacency is determined by the folding rule (the heuristic mapping from 1D byte offsets to 2D pixels) rather than by program layout, and the per-window/global summarization may obscure fine-grained structural transitions (e.g., basic block or section boundaries) and attenuate semantically meaningful patterns. Vectorbased approaches suffer from the inherent loss of important connectivity between code blocks or spatial placement information in the program flow during the vectorization process and are vulnerable to executable file deformation [4], [5]. GNN-based approaches are considered limited in terms of practicality because of performance variability depending on the choice of architecture and hyperparameter settings and the complexity of processing large graphs [14].

To address these limitations, this study proposes KDEBinViz as a viable method for visualizing the structural information of executable files. The proposed technique utilizes disparate levels of information, including low-level raw byte array information, statistical information representing the distribution of byte values, and the number of instructions and the size of basic blocks. These elements reflect the control flow and structure of the code.

This technique then converts these elements into a twodimensional image, reflecting the structural information [15]. In this image, the high-density regions of data distribution or structural similarities between code blocks are represented as density-based visual patterns. These patterns are optimized for the local filter structure of the CNN. This optimization improves the learning efficiency and enhances the visual interpretability [6], [30].

KDEBinViz directly addresses this limitation by fundamentally shifting the visualization technique. Rather than directly mapping byte values to pixels (as in grayscale), our method first processes static features-ranging from byte-derived sequences (e.g., block histograms) to structural, control-flow-based features (e.g., basic block instruction counts)-and then visualizes their statistical density distribution using KDE. This density-based representation is inherently more robust to the superficial visual artifacts that plague grayscale methods. While these artifacts often manifest as specific byte values at particular locations (e.g., fixed offsets), their influence on the statistical distribution of the underlying feature sequences (like instruction counts or even block histograms) is less pronounced. By capturing the underlying structural logic rather than superficial byte patterns, KDEBinViz is designed to maintain robust performance under a strict, leakage-controlled evaluation.

## III. KDEBINVIZ: PROPOSED METHOD

In this section, we propose and describe KDEBinViz, a novel executable visualization method based on KDE. The objective of KDEBinViz is to address the limitations of the existing visualization and feature representation methods, as previously discussed, to represent executable structural information. In the following sections, we describe the comprehensive process flow of KDEBinViz (Section III-A) and the implementation details of each core component sequentially.

## A. OVERVIEW OF KDEBINVIZ

This section describes the overall process flow and design concept of the proposed KDEBinViz method. It is a three-stage pipeline that extracts structural features into sequences, refines these sequences, and visualizes them as 2D density images for CNN input. The overall process flow and an example of the visual results for each step are shown in Figure 3.

The initial step, data extraction, involves the collection of extractable static structural information from an executable file. This process involves the extraction of byte arrays and their derived block-wise average values and histogram arrays. For the basic blocks, the instruction count and block size are sequentially extracted according to the code flow to form an input sequence.

In the subsequent data processing phase, the extracted input sequences are refined to an optimized format for KDEbased visualization. Given KDE's sensitivity to outliers, the removal of such data points is crucial for reducing statistical distortions and enhancing the quality of input data [31], [32]. This guarantees that no outlier images are generated during the KDE-based visualization stage. It has been demonstrated that the exclusion of outliers from datasets can enhance the classification performance of CNNs [33]. Consequently, we anticipate that the prevention of outlier image generation in this study will also have a positive influence. In this study, we further apply a proposed sequence expansion technique to the input sequence after removing the outliers to emphasize the density representation. This aims to improve the efficiency of CNN training and classification performance.

FIGURE 3. Overview of the KDEBinViz pipeline. Extracted sequences from executables undergo outlier removal, optional initial normalization/expansion, and final normalization before KDE visualization transforms them into images.

<!-- image -->

In the third step of the visualization process, a twodimensional density-based image is generated using KDE based on the refined input sequence. The static structural elements of the executable, including high-density regions of data and code block boundaries, are represented as density patterns suitable for CNN training.

The following sections describe the implementation of each step in detail.

## B. STRUCTURAL FEATURE EXTRACTION FROM EXECUTABLES

This section delineates the initial phase of KDEBinViz, which entails the aggregation of static structural information and construction of input sequences. The binary of an executable file and the control flow of its code contain various structural features that form the foundation for constructing an input sequence. KDEBinViz extracts static structural information from the executable file and basic blocks to organize the input sequence.

## 1) BYTE-BASED FEATURES

This section describes the process of extracting byte-bybyte information from an executable file and arranging it into an input sequence for the KDE-based visualization. KDEBinViz extracts raw byte arrays from all binaries or executable code regions. The program divides the data into blocks, extracts the average values and histograms for each block, and converts them into arrays. Each of these three types of input sequences reflects different structural features. The representation of raw byte arrays is straightforward and can reflect data structure density, rendering them suitable for fundamental classification tasks. Average value arrays, however, offer a succinct representation of structural features by summarizing code distributions. Histogram arrays have been shown to reveal structural features, including static data and inserted padding.

<!-- image -->

Figure 4 provides a conceptual representation of the overall byte-based feature extraction process. The subsequent step in the byte array extraction process involves data extraction from the entire binary or executable section. For illustration, the latter is referred to as the ''.text'' section. The subsequent organization of the extracted byte array is contingent on the intended utilization of the extracted data.

FIGURE 4. Overall process of byte-level input construction from binary files.

<!-- image -->

## a: RAW BYTE ARRAY

The raw byte array of an executable file is organized using the simplest preprocessing method. The conversion process involves the sequential extraction of byte values from the executable file or code sections, forming a one-dimensional array, as illustrated in Figure 5. While this method does not directly reflect the execution flow or structure, it can capture low-level visual variations, such as overall byte density patterns or differences in the types of data that make up the file. This makes it effective for simple categorization tasks or when code analysis is difficult because of obfuscation.

FIGURE 5. Construction of a byte array from the whole binary or code sections.

<!-- image -->

## b: AVERAGE VALUE ARRAY

The average value array is a data structure that divides the raw byte array into a predetermined number of blocks (e.g., 8,192) and converts it into a one-dimensional array by computing the average byte values in each block. Although this approach is limited in its ability to fine-tune complex control-flow patterns within an executable space, it can succinctly summarize structural density distributions IEEE AccesS'

<!-- image -->

FIGURE 6. Overview of the average value array generation process.

<!-- image -->

FIGURE 7. Overview of the histogram array generation process.

<!-- image -->

or differences in data concentration. This approach facilitates the efficient learning of the overall structural patterns by CNNs and offers the advantage of being highly efficient in terms of computational complexity and memory usage. Figure 6 illustrates the procedure for generating the average value array.

## c: HISTOGRAM ARRAY

The histogram array method is a data structure conversion technique that transforms a raw byte array into a onedimensional array. This conversion is achieved by partitioning the raw array into a predetermined number of blocks, which can be set to 32 in this case, and subsequently computing a histogram for each block. This method provides a quantitative representation of the pattern of occurrence of byte values within each block, as well as the frequency with which specific values are inserted repetitively (e.g., padding and junk bytes). Compared to an array of average values, this method offers a more effective representation of structural distributions. These structured distributions can reveal local heterogeneity owing to resource mixing and obfuscation, and provide a basis for CNNs to effectively identify them. Figure 7 illustrates the procedure for generating the histogram array.

## 2) BASIC BLOCK-BASED FEATURES

A basic block is defined as the smallest unit of control in the execution flow, comprising a set of instructions that originate from a single-entry point and are executed sequentially without branching. This unit, which is characterized by its increased granularity relative to a function, facilitates a more precise capture of the control flow within an executable. This is noteworthy for its effectiveness in visually representing the structural and computational densities of code regions [27].

KDEBinViz extracts the fundamental components from an executable file according to its execution flow. It then extracts the number of instructions and the block size to construct the input sequence.

FIGURE 8. Overview of instruction count and block-size sequence construction.

<!-- image -->

KDE-based visualizations have been employed to elucidate the distribution of values and patterns of change from these input sequences. For instance, in a sequence of instruction counts, the presence of a pattern of large values in specific bins may indicate that these bins correspond to areas of computational intensity. In a block-size sequence, unusually large values or a pattern of clustering of certain values in certain bins can be indicative of possible structural changes resulting from padding or the insertion of artificial code (e.g., NOPs). These characteristic density distributions and patterns of change can contribute to the effective training of CNN models. Conversely, in highly obfuscated or packed executables, the disassembler may encounter difficulties in separating the basic blocks accurately. This can directly affect the quality of the extracted structural feature sequences and the subsequent visualization results.

Figure 8 illustrates the procedure for extracting basic blocks from an executable using a disassembler, collecting instruction counts and block sizes, and converting them into input sequences based on basic block control-flow.

The analysis commences at the entry point, defined as the earliest executed code location in the executable, and proceeds by sequentially collecting structural information on reachable basic blocks through a depth-first search (DFS). Independent basic blocks that are not connected to the entry point (e.g., GUI event routines or separate subroutines) are then sorted by address order in the code. Furthermore, DFS is performed to analyze them comprehensively. Duplicate nodes are excluded from this process. Ultimately, the instruction count and block-size information extracted from the basic blocks along the navigation path are converted into input sequences for KDE-based visualization.

## 3) SEQUENCE CONSTRUCTION AND ORDERING

The previously delineated byte-and basic block-based structural features should be converted into ordered input sequences for the KDE-based visualization.

The following sorting criteria were applied by KDEBinViz for each feature type.

Byte-based sequences (e.g., raw byte, average value, and histogram arrays) adhere to either the byte offset order or fixed block order, contingent upon the array creation criteria. This was designed to allow the CNN regional filters to learn the distributional differences between neighboring bins effectively.

After constructing the basic block control-flow graph (BBCFG), a basic block sequence is generated by performing a DFS starting at the executable's entry basic block. To ensure a deterministic traversal order, successor basic blocks are visited in ascending order of their start addresses. This process further explores basic blocks that are unreachable from the entry to maximize coverage of the executable's control-flow structure. This approach maintains a sequential flow of control between blocks and organizes the input sequence in a manner that enables the CNN to identify patterns of structural density.

Accordingly, KDEBinViz organizes input sequences by sorting them according to their type of structural information. This approach is used to preserve the structural meaning and maximize the likelihood of visual recognition. This phenomenon can facilitate the efficient learning of CNNs in terms of their overall structural patterns.

## 4) SEQUENCE OUTLIER REMOVAL

Weremove only extreme upper-tail outliers that would distort KDE images, preserving structurally meaningful variation. Although each element in the input sequence encodes meaningful structural information, the KDE-based visualization results can cause the major distribution characteristics to be overly compressed or distorted when extreme values are present. Therefore, to maintain the visualization quality and clearly express the underlying structural patterns, we treat such extreme values as outliers for the purpose of KDE-based visualization and remove them in a preprocessing step.

KDE is sensitive to outliers because it creates individual kernel functions for each data point and estimates the overall density function by accumulating them [31], [32]. In particular, extreme outliers that deviate significantly from the primary distribution can result in distorted density patterns or overcompression of the fundamental distribution characteristics.

Conventional methods like Z-score or IQR, which use fixed, magnitude-based thresholds, do not reflect the relative distributional structure and perform poorly on our sequences, which often have highly skewed, long-tailed, or multimodal distributions. In this study, we review outlier detection techniques that utilize probability density functions based on normal distributions. Univariate normal distribution-based filtering is a widely employed method; however, if the input data do not meet normality, it may lead to an over- or underestimation of the overall distribution, thereby compromising the reliability of outlier detection. Multivariate normal distribution extensions are also available; however, they are not directly applicable to the one-dimensional sequence structures that are the inputs of this study, because they are multidimensional. Moreover, they have fundamental limitations for non-normal and long-tailed distributions.

To provide a more intuitive illustration of the complexity of these data distributions, Figure 9 presents examples of extreme skewness and multimodal distributions observed in real input sequences as well as distributions that should be treated as normal. As illustrated in the figure, the input sequence exhibits a multilayered IEEE AccesS'

<!-- image -->

FIGURE 9. Representative examples of heterogeneous data distributions observed in structural features extracted from executable files. (a) Skewed distribution with low-value concentration and extreme outliers in the upper range. (b) Multimodal distribution showing multiple density peaks and grouping effects. (c) Acceptable but non-Gaussian distributions that should not be misclassified as outliers. These cases illustrate the limitations of traditional filtering methods based on normality assumptions in handling structurally meaningful inputs.

<!-- image -->

density structure that is challenging to represent using a single mean or variance. This suggests that traditional statistical filtering methods that assume normality are inadequate for handling such structures and are difficult to apply to our highly skewed, multimodal data distributions.

We employ a two-stage, adaptive outlier-removal technique (Algorithm 1) to address the limitations of traditional filtering methods on non-normal, skewed, or multimodal distributions. The initial step (Stage 1) eliminates extreme outliers using a robust upper threshold based on the median and the median absolute deviation (MAD). We use a robust MAD defined as the larger of MAD over all values and MAD over distinct values (duplicates removed). This is crucial because a standard MAD, when applied to sequences with many values clustered at the median (common in our data), may collapse toward zero, underestimating the true scatter. Stage 1 sets the threshold to whichever is larger: the median plus three times the robust MAD or three times the standard deviation of the input sequence, so the threshold does not become artificially low when dispersion estimates collapse under median ties or low spread. In the subsequent step (Stage 2), Stage 2 sets the final upper bound to the 99.95th percentile of the Stage-1-stabilized data. This percentile-based approach bounds the distribution's upper tail without assuming normality, minimizing visualization distortion while preserving structural features. If the retained values after Stage 2 are all identical, KDE rendering cannot proceed on a constant set; therefore, we revert to the original sequence for visualization.

In the actual implementation, rather than removing the filtered elements, we replace them with ''NaN'' values. This ensures that their positional alignment is preserved for the subsequent KDE-based visualization process; however, they are ignored in the density calculation.

<!-- image -->

IEEE AccesS'

## Algorithm 1 Two-Stage Robust-Percentile Filtering

Require: Ensure: Xfi nal

X (1D numeric array), k ← 3 . 0, c ← 1 . 4826, p ← 99 . 95 (filtered 1D array)

## Stage 1: Robust Outlier Removal

- 1: m ← Median( X )
- 2: X unique ← Unique( X )
- 3: MAD uniq ← Median( { | xu -Median( X unique ) | ∣ ∣ xu ∈ X unique } )
- 4: MAD full ← Median( {| x -m | | x ∈ X } )
- 5: MADS , U ← c · max( MAD full , MAD uniq )
- 6: T mad ← m + k · MADS , U
- 7: T std ← 3 · StdDev( X )
- 8: T 1 ← max( T mad , T std ) ▷ Use max for minimum threshold floor
- 9: Xfi ltered ←{ x ∈ X | x &lt; T 1 } Stage 2: Percentile-Based Final Filtering
- 10: Tfi nal ← Percentile( Xfi ltered , p )
- 11: Xfi nal ←{ x ∈ X | x ≤ Tfi nal }
- 12: if Unique( Xfi nal ) has 1 element then ▷ Handle constant array exception
- 13: return X
- 14: end if
- 15: return Xfi nal

FIGURE 10. Comparison of outlier removal using (a) KDEBinViz, (b) Z-score, and (c) IQR. The upper row shows retained samples whereas the lower row shows removed outliers. Unlike Z-score and IQR methods that can either over-remove or under-filter, KDEBinViz effectively eliminates extreme outliers while preserving the core distribution structure.

<!-- image -->

As illustrated in Figure 10, KDEBinViz demonstrated advantage over the conventional Z-scoreand IQR-based outlier removal methods in terms of its effectiveness in removing extreme outliers while preserving the central density structure. This efficacy is evident even when addressing input sequences that exhibit severe skewness or multimodal distributions.

For comparison, a Z-score-based filtering threshold of 3.0 is established, and an IQR-based filtering multiplier of 1.5 is determined. As shown in Figure 10, the proposed data-adaptive outlier removal technique effectively identifies and removes outliers (removed samples) without excessively removing the core distribution of the data. In contrast to the Z-score and IQR methods, which tend to either over-remove or under-remove extreme values, the proposed technique contributes to achieving robust outlier removal while preserving the structural consistency of the input sequence.

- ▷ Return original sequence

## 5) SEQUENCE REFINEMENT AND NORMALIZATION

KDEBinViz systematically performs additional sequence expansion and normalization of the input sequence after removing outliers. In this study, we apply a unique sequence expansion technique to emphasize the density representation to improve the efficiency of CNN training and classification performance.

To optimize the visual presentation and accentuate the structural information, the input sequence undergoes four distinct processing methodologies. The primary elements are RAW, BASE, EXTEND, and SQUARE\_EXTEND. The RAW method utilizes the original sequence without the application of any preprocessing techniques, whereas the BASE method preserves the values themselves while eliminating outliers. The EXTEND method involves the iterative insertion of values based on the relative size of each value, with larger values resulting in larger density regions. The SQUARE\_EXTEND method resembles EXTEND; however, it provides a more pronounced visual weight by scaling the number of insertions in proportion to the square of the value. By representing structurally significant values in a larger area, this sequence expansion method encourages the CNN model to learn the structural density differences more effectively.

However, it should be noted that the EXTEND and SQUARE\_EXTEND methods can excessively increase sequence length. Therefore, scaling should be implemented to prevent this. The sequence is initially scaled to a value of 1.0 or less through maximum normalization. This is done to maintain the relative value magnitudes within each sequence while ensuring that operations with the scale factor, which controls the number of iterative insertions, are applied consistently. Subsequently, the normalized values are multiplied by the scale factor to determine the number of iterative insertions contingent on the selected scaling method. Each value is scaled proportionally to its size or its square, and the entire sequence is scaled in a weighted fashion. In this study, scale factors of 20 and 10 are employed for the EXTEND and SQUARE\_EXTEND methods, respectively. This results in approximately 18 and 81 iterative insertions for a normalized value of 0.9, respectively.

The expanded sequences are subsequently rescaled back to the interval [0, 1] using min-max normalization and serve as the input sequences for KDE-based visualization.

This refinement and normalization approach is designed to minimize visual distortion while allowing the CNN to effectively recognize density differences based on an executable structure.

## C. KDE-BASED VISUALIZATION

KDEBinViz employs the KDE method to transform a refined input sequence into a two-dimensional density-based image, which serves as the learning input for the CNN model. The KDE estimates the density by smoothing the distribution of the data, creating a smooth, continuous curve based on the density of the actual data points rather than following a predetermined distribution assumption.

This section delineates the concept of the KDE, its application in generating 2D images, the structural information represented in the visualization process, and its compatibility with CNNs.

## 1) OVERVIEW OF KERNEL DENSITY ESTIMATION

KDEBinViz applies 2D Kernel Density Estimation (KDE) to generate a contour image, mapping the sequence index to the x-axis and its value to the y-axis to visualize their joint distribution. This process considers both the sequence location and value simultaneously. The sequence index is mapped to the x-axis, and the sequence value is mapped to the y-axis. This process estimates the joint distribution of the two variables. The image is then generated using the estimated distribution. This approach offers the benefit of quantifying the frequency of a value's occurrence in the input sequence and providing a visual representation of its distribution within the sequence. Furthermore, the density distribution depicted in the image effectively reflects the boundary, concentration, and repetition patterns that the local filters can detect [6].

The KDE does not presuppose a particular distributional form (e.g., normal) when estimating the data distribution. Instead, it estimates the overall distribution by smoothly superimposing a kernel function onto each data point [15]. This nonparametric approach is effective for visually representing structural information in executable files because it can naturally reflect noise or structural variations in the data.

As illustrated in Figure 11, the images generated by KDE reveal various structural features of the input sequence.

The initial example illustrates how specific values within a sequence manifest as repetitions, leading to an overlap of kernels in these instances. This phenomenon culminates in the emergence of high-density regions. This concentration of density has been observed in situations involving repeated instructions, data, or similar block structures occurring in succession. Conversely, when values are distributed uniformly over a broad range, they manifest as low-density, a phenomenon prevalent in regions of the code comprising a mixture of diverse instructions or in data segments characterized by dispersed constant values.

The second example illustrates a scenario in which the value distribution in a sequence undergoes substantial changes from one point to another. This phenomenon is indicative of functional boundaries, branch transitions, alterations in the block structure, and other characteristics. Within the KDE image, this is manifested as a pronounced shift in the contour line or discontinuity in the boundary.

Thefinal example delineates a recurring pattern manifested in the repetition of analogous values within a sequence, culminating in the formation of periodic bands of contour lines in the KDE images. These repetitive patterns are manifested in NOP blocks aligned with a specific size, arrays of repeating constant values, or static data regions emerging at regular intervals.

<!-- image -->

CNNs are engineered to discern pattern variations among neighboring image regions with high accuracy. Consequently, visual patterns such as boundaries, regions of concentration, and repetitive structures that manifest in the density-based images generated by KDE can directly contribute to enhanced classification performance and interpretability.

## 2) VISUALIZATION PROCESS AND IMAGE CONSTRUCTION

Therefined input sequences are converted into two-dimensional density images using KDE ( x -axis: sequence index, y -axis: value) and used as fixed-size inputs for the CNN. The following section describes the comprehensive protocol for image generation.

To improve visualization quality and computational efficiency, we employ run-length-weighted compression (Algorithm 2). This technique collapses a run of repeated values (e.g., xi = xi + 1 = ··· = xi + k ) into a single point xi and assigns it a weight w = k + 1, thereby reflecting the relative density magnitude of the run's contribution to the KDE. Furthermore, in instances where the run length exceeds a predefined threshold (e.g., 10), the run is subdivided into multiple smaller blocks, and each block is assigned a distinct weight to mitigate the accumulation of high density. This compression scheme is effective for data structures characterized by repeated values on the evaluated dataset. Its efficacy is particularly pronounced when applied to block histogram arrays derived from raw byte arrays or to the sequence expansion methods EXTEND and SQUARE\_EXTEND. The compressed sequence is then converted into a contour density image using a two-dimensional KDE algorithm based on a Gaussian kernel.

## Algorithm 2 Run-Length Weighted Compression (Capped)

Require: Input sequence X = [ x 1 , x 2 , . . . , xn ], cap value c ← 10

Ensure: Compressed values V , weights W , representative indices I

- 1: Initialize empty lists: V , W , I
- 2: Group X into consecutive runs of equal values: R = { ( vj , wj , i j ) } m j = 1
- 3: for each run ( vj , wj , i j ) in R do
- 4: while wj &gt; 0 do
- 5: Set weight w ← min( wj , c )
- 6: Append vj to V
- 7: Append w to W
- 8: Append i j to I
- 9: Update wj ← wj -w
- 10: end while
- 11: end for

The visualization in this study is implemented using Seaborn's kdeplot() function, which is a visualization library in a Python environment that supports high-quality contour image generation, color filling, and flexible parameter adjust- IEEE AccesS'

<!-- image -->

FIGURE 11. Examples of KDE-based visualizations for different input sequence structures. (a) High/low density regions. (b) Boundary shifts. (c) Periodic repetition patterns.

<!-- image -->

ment. Seaborn is one of several libraries offering different visual styles and rendering qualities. In this study, we found that the kernel density calculation and rendering method of Seaborn provided the most reliable implementation of visual structure clarity and density-based boundary representation.

Given that the application of identical KDE parameters to disparate tools may yield divergent results owing to fundamental implementation or rendering discrepancies, we advocate the use of Seaborn to ensure the reproducibility of our experiments and the caliber of our visualizations.

The following settings are applied for KDE visualization. Initially, the ''fill'' option is designated as ''True,'' thereby initiating the process of assigning color to the contour regions. Concurrently, the color map (cmap) is configured to the default setting of ''viridis,'' thus ensuring that colors are mapped according to density values. This approach can help CNN regional filters identify spatial density variations more accurately and delineate structural boundaries. Additionally, it can facilitate visual recognition and the distinction of differences in density distributions, such as boundaries, regions of concentration, and repeating patterns. The ''kernel bandwidth adjustment factor'' (bw\_adjust) is set to 0.5 from its default value of 1.0 to achieve a more precise representation of the features. Additionally, the threshold value, which determines the minimum density level during visualization, is adjusted to 0.001 from a default setting of 0.05. This modification is implemented to ensure the inclusion of relatively low-density regions during visualization. However, when the raw byte arrays are visualized in their original state, the threshold value is set to a default value of 0.05. This is done to avoid degradation in visualization quality caused by excess data, which would result in the dilution of features that may indicate differences from other samples. To ensure consistent visualization quality and computational stability for input sequences of different sizes, the grid size is set to 60, and the contour levels are set to 20. However, the grid size is increased in two steps, 80 and 200, only in the event of errors occurring during the visualization process (indicating a necessity for increased resolution). The ''cut'' option, which governs the extent to which the range is expanded when drawing density contours, is modified from its default value of three to five. This adjustment is made to minimize cropping in the visualization area. The values of the KDE settings used in this study are determined through preliminary experiments and analyses that considered the distributional features of the dataset.

FIGURE 12. Example of KDE-based input processing in KDEBinViz. (a) Scatter plot of the input sequence. (b) 1D KDE plot showing probability density estimation. (c) Two-dimensional KDE visualization used as CNN input.

<!-- image -->

As illustrated in Figure 12, the KDEBinViz process involves the sequential conversion of an input sequence into a visual representation from both one-dimensional (1D) and two-dimensional (2D) KDE perspectives.

Panel (a) shows a scatter plot that integrates the numerical values of the input sequence with its sequence index. This provides a graphical depiction of the structural development of the sequence. (b) displays a 1D KDE graph computed over sequence values. This graphical representation enables visualization of the distribution of values. (c) presents a 2D KDE image. In this image, high-density regions are highlighted and visualized based on the joint distribution of sequence indices and values. This representation intuitively demonstrates how the structural density differences in the input sequence are represented in image form.

A notable challenge arises in the generation of fixed-resolution images for CNN input because the length of the input sequence exhibits variability across different executables. Typically, interpolation or padding techniques are used to equalize sequence lengths. However, these methods risk distorting the sequence's structural features and underlying data distribution, compromising the reliability of the visual patterns. KDEBinViz employs an alternative approach to circumvent such distortions. Rather than artificially varying the sequence length, the resolution of the resulting image is set to a fixed size (e.g., 256 × 256 pixels) during the visualization phase using KDE. By establishing the final image resolution in this manner, KDE can generate a fixed-size image irrespective of the length of the input sequence because it performs a density estimation within this specified resolution range. This approach preserves the structural meaning of the original sequence without distortion owing to length conversion while producing a consistent 2D image that satisfies the input requirements of the CNN.

Conversely, when the sequence values are concentrated within a narrow range, as illustrated in Figure 13(a), rendering the image based on the full range can result in the true density distribution being thinly compressed in the center of the image, whereas the top and bottom are filled with unnecessary white space, as illustrated in Figure 13(b). This phenomenon can diminish the visual emphasis on density-based structural information, thereby impeding the capacity of the CNN model to discern structural patterns.

FIGURE 13. Effect of axis cropping in KDE-based visualizations. (a) Scatter plot of the input sequence. (b) KDE image without cropping. (c) Cropped KDE image emphasizing meaningful density structures.

<!-- image -->

Weemploy an ''axis cropping'' technique (Algorithm 3) to address the issue of excess visual blank space (Figure 13(b)). This technique automatically calculates the bounding box of all generated density contour lines and sets the final x - and y -axis ranges to match this box. By scaling the informative, density-driven regions to fill the entire image (Figure 13(c)), this cropping allows the CNN's local filters to learn the structural patterns with greater precision.

## Algorithm 3 Axis Cropping Based on KDE Contours

Require: Rendered KDE plot object A Ensure: Cropped x- and y-axis ranges for the final image

- 1: Extract contour paths P from A
- 2: Concatenate all vertices V = ⋃ p ∈ P vertices( p )
- 3: Extract x-coordinates X = { vx | ( vx , vy ) ∈ V }
- 4: Extract y-coordinates Y = { vy | ( vx , vy ) ∈ V }
- 5: Compute bounds: x min = min( X ) , x max = max( X )
- 6: Compute bounds: y min = min( Y ) , y max = max( Y )
- 7: Update x-axis range in A : set\_xlim( x min , x max)
- 8: Update y-axis range in A : set\_ylim( y min , y max)

## 3) VISUALIZATION EXAMPLES AND INTERPRETABILITY

KDEBinVizvisualizations demonstrate that executables from the same family or packaging tool exhibit similar structural density patterns, which serve as a reliable foundation for classification.

## a: COMPARISON WITH GRAYSCALE IMAGE-BASED EXECUTABLE VISUALIZATION

The conventional methodologies employed to visualize executable files are predicated on raw byte arrays. In this paradigm, each byte value is converted into a pixel and represented as an image through the following straightforward process, which allows the visualization of byte patterns in executable files. It has been employed for various tasks, including malware classification.

It has also been proposed that histogram distributions be extracted over the entire byte array and used as feature vectors [34], [35]. However, the utilization of these approaches has predominantly focused on numerical feature extraction, and there is a paucity of studies extending these methods to visual structure representation or conversion to KDE-based images as inputs for CNN models.

<!-- image -->

IEEE AccesS'

KDEBinViz enhances both the structural recognizability and visual expressiveness of data by extending the raw byte, block average value, and block histogram arrays derived from them into visual images through KDE. This process yields density patterns that exhibit improved smoothness and structural integrity compared with grayscale-based images. Furthermore, it establishes a foundation for CNN models to discern density variations and boundaries with high efficacy.

Figure 14 compares the results of KDEBinViz's byte-based visualization with a grayscale-based image for the same executable file. At the base of each result, a scatter plot of the input sequence distributed in 2D space is shown to provide an intuitive view of the correlation between the visualization image and the original data distribution.

The grayscale-based method, represented by (a), involves the conversion of byte values into pixels. However, this method is constrained by its inability to accurately depict underlying structures or significant boundary information.

Conversely, (b)-(e) show KDE-based visualizations that reveal the areas of density concentration, structural boundaries, and value distribution patterns more clearly.

(b) provides a visual representation of the KDE distribution of the byte values, and (c) presents the KDE results based on the block average value. (d) and (e) show the results of the block histogram-based visualization, where (d) is the RAW type generated without outlier removal, and (e) is the BASE type with outliers removed. The BASE type (e) exhibited a more pronounced density distribution and discernible structural boundaries than the RAW type. This observation underscores the idea that eliminating outliers from an input sequence can enhance the clarity and interpretability of the resulting visual representation.

It is evident that (a), (b), and (c) are byte-array-based inputs. The range of values that can be represented by these inputs is constrained to the interval 0-255. Conversely, (d) and (e) show block histogram-based inputs, where the value scale can vary considerably based on the block size. Specifically, the RAW type (d) demonstrates that the density representation is distorted because of the overextended numerical distribution with no outliers removed, whereas the BASE type (e) exhibits a satisfactory representation of the central density distribution through the outlier removal process.

Consequently, the visualization method of KDEBinViz addresses certain constraints of the grayscale-based method, thereby enhancing visual interpretability and learning efficiency by converting input sequences into a format compatible with CNN models.

## b: VISUAL PATTERN SIMILARITY AMONG SAMPLES GENERATED BY PACKAGING TOOLS

KDEBinViz is designed to leverage byte-based sequences and control flow-based input sequences, such as instruction counts or block sizes based on basic blocks. These sequences contain structural information that reflects the control flow of the executable code and yield visualizations IEEE AccesS'

<!-- image -->

FIGURE 14. Visualization of a single executable: (a) grayscale image and (b-e) KDE images from raw bytes, block averages, and histograms with and without outlier removal. Scatter plots show corresponding input distributions.

<!-- image -->

FIGURE 15. 2D KDE visualizations of input sequences from AutoIt-packed executables: (a) instruction count and (b) basic block size. Samples generated using the same version of a packaging tool consistently exhibit similar structural patterns, whereas samples produced by different versions often demonstrate noticeable structural variations.

<!-- image -->

with interpretable patterns, such as computationally intensive regions, code block boundaries, and the structural repetition of similar code blocks.

AutoIt is a software tool that packages automation scripts into standalone executables for the Windows environment, embedding the user script, a fixed runtime stub, and a script interpreter that dynamically executes the script at runtime.

This structural feature ensures that executable files created with the same version of AutoIt maintain a consistent code execution flow, even if the inserted scripts differ. Consequently, when employing KDEBinViz to visualize these executable files, a high degree of similarity emerges, attributable to the uniformity of the embedded runtime stub and script interpreter. However, if the version of the AutoIt program differs, variations in the control flow-based sequences may arise due to modifications in the runtime stub code or the implementation of the script interpreter. AutoIt version differences can be indirectly inferred by examining the metadata of the generated executables, which includes compiler and linker version information used in building the stub code.

Figure 15 illustrates the results of extracting and visualizing control-flow-based input sequences from samples generated by different versions of AutoIt programs.

Image (a) is generated based on the basic block instruction count array, whereas image (b) is generated based on the block size array. When the AutoIt versions are identical, as indicated by the compiler version employed to generate the stub code, a high degree of consistency is observed for both density distribution and boundary features. However, in cases where there are discrepancies between versions, disparities in visual patterns may become evident. Specifically, the visualization results demonstrate a high degree of similarity when the version difference is minimal, as illustrated by the central image.

These findings indicate that KDEBinViz can effectively capture variations in executable file packaging tool versions through control-flow-based sequences, which can enhance the CNN model's capacity to learn and achieve more precise sample identification performance.

## c: VISUAL PERCEPTION DIFFERENCES BASED ON SEQUENCE EXPANSION METHOD

Before visualizing the input sequence, KDEBinViz is designed to expand the sequence in various ways to highlight or weigh the structural information.

The four sequence expansion methods examined in this study-RAW,BASE,EXTEND,andSQUARE\_EXTEND-induced differences in the degree of emphasis and visual representation of the structural features of the input sequence. The RAW method maintained the integrity of the original sequence to reflect its natural distribution. However, the presence of extreme outliers can distort the visualization results. The BASE method is a data-refinement technique that eliminates extreme outliers while preserving the overall distribution of the input sequence. The EXTEND method is a data-processing technique that expands the sequence proportionally to the magnitude of the values, thereby increasing the visual weight of bins with large values. The SQUARE\_EXTEND method implements an expansion proportional to the square of a value. This results in relatively large values being assigned stronger weights, thereby maximizing their visual representation.

These scaling methods function as design elements for assigning semantic-based weights to input sequences. It demonstrates that the EXTEND and SQUARE\_EXTEND methods exhibit increased sensitivity to intricate structural disparities. This heightened sensitivity can facilitate the enhancement of the capacity of CNN models to discern subtle variations in visualization outcomes with greater clarity. However, this emphasis on structure can have a deleterious effect on classification performance if it overemphasizes the variation within the same class, suggesting a trade-off between structural representation resolution and classification stability.

Figure 16 compares the results of the KDE-based visualizations generated by applying four different scaling methods to the same input sequence: (a) original sequence (RAW), (b) after outlier removal (BASE), (c) EXTEND scaled proportionally to the value size, and (d) SQUARE\_EXTEND scaled proportionally to the value squared. This figure illustrates the variation in the density representation of large values based on the scaling method employed.

## IV. EXPERIMENTS AND RESULTS

In this section, we empirically evaluated the impact of different visualization input schemes proposed by KDEBinViz on CNN-based executable classification. The experiments were designed based on the variation in the classification performance according to the input type and sequence organization strategy. Specifically, this study evaluated both byte-based and code structure-based input sequences and determined whether KDEBinViz visualization has advantages over grayscale-based methods in structural representation and classification performance.

FIGURE 16. KDE-based visualizations of input sequences using four different expansion strategies. (a) RAW: Original sequence without modification. (b) BASE: Sequence after outlier removal. (c) EXTEND: Sequence expanded proportionally to value magnitude. (d) SQUARE\_EXTEND: Sequence expanded proportionally to the square of value magnitude, emphasizing regions with larger values.

<!-- image -->

## A. EXPERIMENTAL ENVIRONMENT AND DEFAULT SETTINGS

In this study, the experiments were conducted entirely in a Python 3.12 environment, using NumPy 2.3.2 for data processing and PyTorch 2.9.0 [36] for training the deep learning model. To extract basic block-based input sequences from executable files, we used Ghidra 11.3.2 [37] together with Pyhidra 1.3.0, which enables invoking the Ghidra API from Python scripts.

The control-flow-based input sequences (basic block instruction count array and block size array) were conducted by first constructing a BBCFG after auto-analysis with the default analysis option, and then sequentially extracting the instruction count and block size of the basic blocks according to the control flow. Byte-based input sequences (raw byte array, block average value array, and block histogram array) were extracted using Python scripts with no additional programs or libraries.

The generation of the KDE-based visualization images was based on the kdeplot() function of the Seaborn 0.13.2 library [38], and CNN training and evaluation were performed consistently in the same hardware and software environments.

The primary parameters employed for preprocessing the input sequences and visualization of the KDE are listed in Tables 2 and 3, respectively. Unless otherwise indicated, all experiments in this study were conducted using these default settings.

Note that the value of the thresh parameter in Table 3 is conditionally assigned based on the input type: it is set to 0.05 for raw byte arrays and 0.001 for other types of input.

TABLE 2. Preprocessing parameter settings.

TABLE 3. Visualization parameter settings.

## B. EXPERIMENTAL DATASETS

To evaluate the effectiveness of the proposed KDEBinVizbased visualization input methods, we constructed executable datasets that contain both malware and legitimate programs. All samples were collected according to predetermined criteria and processed through a common sequence extraction and visualization pipeline, after which a clustering-based preprocessing step was applied as described in the following subsection.

## 1) DATASET PREPARATION

Large-scale datasets collected from real-world environments often contain mixed information from different sources, with filenames and family names that are arbitrarily assigned or even contradictory, resulting in significant label noise. Furthermore, samples in which only a portion of the file is modified to produce a different hash are also collected, leading to many files that are distinct at the binary level but visually nearly identical. For these reasons, using raw samples directly as training data is inappropriate. A preprocessing step is necessary to reduce duplicate samples and label noise, and to reconstruct a label structure suitable for training and validation splits. In our setting, these operations are applied to images generated from two types of input sequences: bytebased input sequences (raw byte array, block average value array, and block histogram array) and code structure-based input sequences (basic block instruction count array and basic block size array).

In this preprocessing pipeline, we first computed a 256-bit hash for each sample using a 16 × 16 perceptual hash

<!-- image -->

IEEE AccesS'

<!-- image -->

(pHash) [39]. Samples with identical pHash values were treated as duplicates; only one representative sample per hash was retained, and the rest were excluded from the clustering step. We then performed two-stage clustering in the pHash Hamming space: at a low distance threshold, we grouped samples with small Hamming distances to form groups of similar images, and we merged these groups into higher-level clusters (hereafter referred to as classes) only when the distance between group representatives was below a class threshold, while conservatively merging or removing very small classes with fewer than 20 unique groups, since our training setup requires each class to contain at least 20 distinct groups. The clustering was carried out as an automated procedure: the group and class thresholds were tuned based on the nearest-neighbor distribution of pHash Hamming distances, and kNN-based label agreement and intra-/inter-class separation were used to select appropriate thresholds. For the byte-based input sequences, we applied this procedure to images produced by the binary byte KDE visualization; for the code structure-based input sequences, we applied it to images produced by the basic block instruction count KDE visualization. All other visualization methods, including the grayscale-based method on the raw byte array and the remaining KDEBinViz visualization methods, were evaluated on top of these two fixed cluster structures so that different visualizations were compared under identical sample and label conditions within each input-sequence family.

## 2) COMPOSITION OF EXPERIMENTAL DATASETS

In this study, we use the term ''packers'' to denote encryptionor compression-based protectors, and ''packaging tools'' to refer to installer- or builder-type tools.

To obtain class labels suitable for CNN training, structurally similar variants should be included in the same class. In constructing the datasets, family names were derived from the original sources: for malware samples, we used the family names provided by MalwareBazaar [40], and for benign programs, we derived family names from the corresponding GitHub project names. For executables created by packers or packaging tools, we additionally used the packer or packaging tool name automatically extracted with Detect It Easy (DIE) [41], an open-source tool for identifying executable file types. The final training classes are defined by the similarity-based clustering procedure described in the previous subsection. Even if binaries share the same family name, they may be split into multiple classes if they form several well-separated clusters in the pHash space. In some cases, samples from different but closely related families are grouped into a single class when they consistently form one compact cluster.

In total, we collected 30,612 Windows PE executables (malware and benign). From this pool we built two cluster-based datasets in parallel, rather than deriving one from the other. For the byte-based dataset, we generated KDE images from the raw bytes of all candidate executables and then applied pHash-based de-duplication, similarity-based clustering, and small-class filtering. This procedure yielded 8,493 executables grouped into 46 refined families (fam-ily\_name) and 8018 groups of similar samples (group\_id).

For the code structure-based dataset, we first extracted executables that appear to have been created by packers or packaging tools from the full pool of 30,612 samples, obtaining 7,536 candidates. Applying the same pHash-based de-duplication, similarity-based clustering, and small-class filtering pipeline to this subset yields 5,081 executables grouped into 14 refined families and 4,921 groups of similar samples. These executables are all classified into a small set of representative packer and packaging-tool families: Inno Setup, MPress, Nullsoft Scriptable Install System variants (nsis, nsis#2, nsis#3, nsis#4, nsis#5), Themida variants (themida, themida#2, themida#3, themida#4, themida#5), UPX variants (upx, upx#2).

In both datasets, family\_name denotes the refined class label and group\_id indexes clusters of visually similar samples; these group IDs are used when forming training and evaluation splits and the per-fold class distributions follow the overall dataset distribution. The final dataset statistics are summarized in Table 4, and the breakdown into malware, benign, and packer/packaging-tool samples is given in Table 5.

TABLE 4. Composition of the experimental executable datasets after de-duplication, clustering, and small-class filtering.

TABLE 5. Composition of malware, benign, and packer/packaging-tool labels in the experimental executable datasets.

Overall, Tables 4 and 5 show that the resulting datasets are strongly imbalanced across families and packers. We deliberately preserve this skew instead of enforcing artificial balance so that the evaluation reflects realistic deployment scenarios in which a small number of campaigns or packers dominate the sample pool.

## 3) CHALLENGES IN CLUSTER CONSTRUCTION

Although the clustering procedure described above yields a label structure that is well suited for group-aware CNN training, constructing these clusters is inherently a compromise. At the group level, we adopted a strict Hamming-distance threshold of 3 on 256-bit pHashes, meaning that images whose 256-bit pHash codes differ in at most three bit positions (3 / 256 ≈ 1 . 17%) were treated as visually near-duplicate and assigned to the same group. At the class level, we merged groups only when the Hamming distance between their representative pHashes is below a dataset-specific class threshold. In practice, this class threshold was set to 32 for the byte-based dataset and 48 for the code structure-based dataset, based on their respective nearest-neighbor distance distributions and the requirement that each class must contain a sufficient number of groups for the group-aware cross-validation protocol described in Section IV-D3. For the packer and packaging-tool dataset, which is heavily dominated by Themida while most other families contribute only a small number of samples, we relaxed this minimum-group requirement to accommodate the strong skew in the underlying label distribution, which resulted in a highly skewed label distribution that should be kept in mind when interpreting the experimental results.

If we choose tighter class thresholds, large original families fragment into many undersized classes that no longer satisfy these minimum-group constraints. Conversely, more permissive thresholds tend to merge structurally dissimilar variants and increase label noise, especially for long-lived families or executables produced by widely reused packers. We therefore tune the group- and class-level thresholds to balance three competing goals: (i) maintaining enough groups per class for reliable, leakage-controlled cross-validation, (ii) achieving high k-nearest neighbor label agreement within each class, and (iii) preserving clear separation between different classes in the pHash space. In this sense, the final family\_name labels should be interpreted as similarity-based clusters tailored to our experimental protocol rather than canonical, vendordefined families.

## 4) SEQUENCE EXTRACTION AND PREPROCESSING

In this study, all collected executables were subjected to consistent preprocessing and sequence conversion to generate suitable inputs for training the CNN model. First, autoanalysis was performed using Ghidra [37] to extract BBCFG information. This process yielded a sequence of basic block instruction count arrays and block size arrays. Subsequently, sequences of raw byte, block average, and block histogram arrays were generated from the complete executable file.

The generated sequences were subjected to a series of preprocessing steps, including outlier removal, expansion methods (RAW, BASE, EXTEND, and SQUARE\_EXTEND), and normalization. These sequences were subsequently converted into two-dimensional contour density images with a resolution of (256 × 256) using KDE.

## C. EXPERIMENTAL DESIGN

This study aims to methodically ascertain whether KDEBinViz, a novel visualization method, can effectively depict the structural characteristics of executable files. This inquiry is of particular relevance, as it seeks to determine the extent to which KDEBinViz can enhance the learning efficiency and generalization performance of CNN-based models. We conducted performance comparison experiments on the visualization methods under the same learning conditions and model structures.

<!-- image -->

## 1) MAJOR EXPERIMENTS

## a: COMPARISON OF BYTE-BASED VISUALIZATION

Byte-based visualization refers to image-based representations derived directly from the linear byte layout of an executable. In our study, this family includes the conventional grayscale baseline and three KDEBinViz-based methods that visualize the raw byte array, the block-wise mean byte-value array, and the block-wise byte-histogram array. We evaluated these methods on a cluster-processed bytebased dataset of Windows executables, where each sample was assigned a refined family label (family\_name) and a similarity-based group identifier (group\_id). The CNN was trained as a multi-class classifier over the refined families, and group-aware cross-validation based on group\_id was used so that near-duplicate samples do not appear in different folds. We compared the classification performance of the different visualization methods to quantify the contribution of KDEBinViz to structural feature representation and prediction accuracy.

## b: COMPARISON OF CODE STRUCTURE-BASED VISUALIZATION

Code structure-based visualization operates on static control-flow features extracted at the basic block level, such as the basic block instruction-count and basic block size sequences produced by KDEBinViz. For these experiments, we used a code structure-based dataset consisting of executables that appear to have been created by representative packers and packaging tools. The dataset is organized into refined packer families and groups of similar samples using the same clustering and filtering pipeline as in the bytebased setting, and the CNN is again trained to predict refined families under the group-aware cross-validation protocol described in Section IV-D3.

## c: IMPACT OF OUTLIER REMOVAL

To examine how the proposed outlier-removal step affects classification performance, we performed a controlled comparison within the byte histogram-based visualization. The RAW setting used the original block-wise byte-histogram arrays as they are when generating KDE images, without any outlier-specific processing. In contrast, the BASE expansion applied the proposed outlier-removal step to each histogram column before KDE rendering, while keeping all other preprocessing and training conditions identical. Comparing RAW and BASE therefore isolated the contribution of the outlier-removal expansion itself, i.e., the effect of suppressing extremely skewed histogram bins that would otherwise distort the images and confound the CNN's classification accuracy.

<!-- image -->

## D. EXPERIMENTAL DETAILS

## 1) INPUT DATA GENERATION AND SCALING

The input for CNN training consisted of two-dimensional density images derived from static features using Kernel Density Estimation (KDE). These images visualize various structural information, including byte distribution, block average value, and basic block instruction data. A color map was used to render the final images.

Furthermore, a range of scaling methods was employed to modify the visual weight of the input data before visualization. For byte-based sequences, the RAW expansion method was applied to the raw byte array, and the BASE expansion method was applied to the block average and histogram value arrays to mitigate frequency skew. We also conducted experiments using the RAW expansion method on a block histogram array to verify the effectiveness of outlier removal. For code structure-based sequences, the BASE expansion method was applied to both the basic block instruction count array and the basic block size array. The EXTEND and SQUARE\_EXTEND expansion methods were also tested to ascertain their impact on classification performance by emphasizing structural density differences.

## 2) MODEL AND TRAINING SETUP

We utilized a ResNet-50 architecture [42] pre-trained on the ImageNet dataset, as the base model. Visualization images were loaded with the Pillow library, converted to threechannel RGB, and uniformly resized to 224 × 224 pixels using Lanczos resampling, which matches the standard input size for this architecture.

Two primary strategies exist for transfer learning: feature extraction (freezing the backbone) and fine-tuning (unfreezing some layers) [43]. While feature extraction is computationally efficient, it can be limited when the source (e.g., natural images) and target (e.g., malware visualizations) domains are significantly different [44]. Recent studies in image-based malware classification suggest that fine-tuning can yield superior performance by allowing the model to adapt and learn domain-specific features from binary visualizations [29], [45].

Based on this, we adopted a fine-tuning approach to allow the model to learn features specific to our KDEbased visualizations. The ResNet-50 backbone was frozen up to layer3, while the final convolutional block (layer4) was unfrozen (requires\_grad = True). All BatchNorm layers within layer4 were subsequently set to training mode (model.layer4.train()).

To stabilize the training of the adapted layers, we employed a differential learning rate. The AdamW optimizer was configured with a low learning rate (e.g., 1 × 10 -5 ) for the unfrozen layer4 parameters and a higher, primary learning rate (1 × 10 -3 ) for the newly initialized fc (classifier)

layer. A batch size of 64 was used. All experiments were conducted with a fixed random seed (Seed = 42) to ensure reproducibility.

## 3) DATA SPLITTING AND LEAKAGE PREVENTION

A methodological challenge in malware classification is data leakage, where visually similar variants of the same executable (e.g., repacked samples) are split across training and test sets. This can lead to artificially inflated performance metrics [46]. To prevent this, we employed a rigorous group-aware splitting strategy based on StratifiedGroupKFold (SGKF), using the group\_id (clusters of visually similar samples identified via pHash, as described in Section IV-B1) as the grouping key. To be explicit, this group\_id was used exclusively as a grouping key for the SGKF splitter to prevent data leakage. The family\_name (the structurally-derived class label from Section IV-B1) served as the target label ( y ) for the CNN model to predict.

For the byte-based malware-benign dataset, we applied a primary 5-fold SGKF as the main cross-validation protocol. For the packer and packaging-tool dataset, which is strongly skewed toward a few dominant families and contains only a limited number of groups for many other families, we instead adopted a 3-fold SGKF with the same grouping constraint, so that each fold still contains a sufficient number of non-overlapping groups per class.

In all cases, the primary SGKF split ensures that all samples belonging to the same group\_id are always kept together in either the training set or the test set, but never both, guaranteeing that the model's performance is evaluated only on sample groups it has not previously encountered. Each primary training fold is further subdivided using a secondary SGKFtocreate a validation set, again respecting the group\_id constraint so that Early Stopping is driven by a validation set with no group\_id overlap with its corresponding inner training set. This two-stage SGKF methodology ensures a leakage-controlled evaluation and provides a robust, realistic measure of the model's generalization performance on unseen executable variants.

## 4) IMBALANCE HANDLING AND OVERFITTING PREVENTION

The dataset exhibits two levels of imbalance: (1) between classes (families) and (2) between groups (group\_ids) within the same class. We employed a sophisticated strategy to address both.

To mitigate inter-class imbalance, we applied Class Weights to the Cross-Entropy loss function. While various weighting schemes exist, the fine-tuning approach (described in Section IV-D2) provides the model with a higher capacity to learn discriminative features. We therefore selected a simple inverse frequency weight ( wc = 1 / ( Nc + ϵ ), where Nc is the number of training samples in class c ). This standard technique assigns a higher penalty to errors on minority classes, compelling the model to utilize its feature representation to focus on them.

TABLE 6. Byte-based visualization experiment for all families. Performance is reported as 5-fold mean ± std (%). Precision, Recall, F1-score, and ROC-AUC are macro-averaged.

To address intra-class imbalance, the training data loader utilized Per-Group Sampling via an AugmentedPerGroupDataset. This sampler ensures that each unique group\_id contributes exactly 10 samples (TARGET\_PER\_GROUP = 10) per epoch, using upsampling (with replacement) for groups with fewer samples and downsampling (without replacement) for groups with more.

Several strategies were employed to prevent overfitting, a known risk when fine-tuning or using upsampling. We applied Data Augmentation exclusively to the training images, including minor random translations (RandomAffine translate = 0.02) and RandomErasing (p = 0.5, scale = (0.02, 0.1)), to regularize the model. In addition, an Early Stopping mechanism was used. The model was trained for a maximum of 100 epochs, and we monitored the validation set loss, terminating training if no improvement was observed for 5 consecutive epochs (Patience = 5). The model weights from the epoch with the best validation loss were restored for final testing.

## 5) EVALUATION METRICS

Model performance is reported as the Mean and Standard Deviation across the 5-fold cross-validation. As noted in Section IV-B2, the experimental datasets are characterized by a significant class imbalance. In such scenarios, standard accuracy is a misleading metric, as a model can achieve high performance by simply classifying the majority class while failing to identify rare families [47]. To provide a comprehensive assessment, we therefore report metrics using two different averaging strategies: Micro-average and Macroaverage. Micro averaged metrics (e.g., micro F1-score) are calculated globally by counting the total true positives, false negatives, and false positives across all samples. This score is heavily influenced by the performance on the most common (majority) classes; by definition, micro F1-score, micro Precision, and micro Recall are all equal to the overall accuracy. In contrast, macro-averaged metrics (e.g., macro F1-score) are calculated by computing the score for each class independently, and then taking the unweighted arithmetic mean of these scores. This approach treats every class as equally important, regardless of its size. The gap between micro F1-score and macro F1-score is a critical indicator of the model's ability to handle class imbalance. A primary goal of our experimental design is to demonstrate a high macro F1-score, proving that our proposed visualization method provides robust features for minority classes. We computed accuracy as well as F1-score and ROC-AUC with both micro and macro averages; in Tables 6 and 7, we reported accuracy and the macro-averaged metrics, focusing on robustness to class imbalance.

<!-- image -->

TABLE 7. Code structure-based visualization experiment for packers and packaging tools. Performance is reported as 3-fold mean ± std (%). Precision, Recall, F1-score, and ROC-AUC are macro-averaged.

## E. EXPERIMENTAL RESULTS AND ANALYSIS

In this section, we methodically assess the impact of KDEBinViz visualization input techniques on the efficacy of CNN-based executable classification, and meticulously analyze the outcomes for each input configuration and preprocessing method.

## 1) SUMMARY OF RESULTS

The experimental results demonstrate substantial disparities in classification performance, contingent on the nature of the input data and the scaling method. These findings are presented in two distinct tables categorized based on the objectives of the experiment. Table 6 provides a synopsis of the outcomes attained through byte-based visualization for all classes, whereas Table 7 offers a comprehensive overview of the results derived from code structure-based visualization for classes comprising packers and packaging tools.

As shown in Table 6, the 5-fold average performance of the baseline grayscale method (raw byte array) was 88.00% accuracy and 89.34% macro F1-score. Notably, this method's accuracy exhibited a standard deviation of ± 4.46%, which was approximately three times higher than that of the proposed KDE (BASE) methods (e.g., ± 1.41% and ± 1.49%). In comparison, all KDEBinViz methods demonstrated superior or competitive performance with greater stability. The raw byte array (RAW, KDE) method achieved the highest macro F1-score at 91.91%, an improvement of 2.57 percentage points over the grayscale baseline. Furthermore, the results highlight the critical impact of the proposed outlier removal technique (BASE). The block histogram (RAW, KDE) method, which did not remove outliers, performed IEEE AccesS'

<!-- image -->

FIGURE 17. Confusion matrices for the code structure-based dataset from a representative fold. (a) raw byte sequence (grayscale, baseline). (b) basic block size sequence (KDEBinViz).

<!-- image -->

poorly (82.78% macro F1-score). However, after applying the BASE expansion (with outlier removal), its performance substantially increased by 7.63 percentage points to 90.41%, achieving the highest accuracy (92.10%) in this experiment.

For inputs based on the code structure (Table 7), the KDEBinViz visualization methods demonstrated high classification performance. The basic block size (BASE, KDE) method attained the highest macro F1-score of 97.59% (with 99.72% accuracy). The instruction count (EXTEND, KDE) method also exhibited strong performance, with a macro F1-score of 93.14%. Conversely, the raw byte array (Grayscale, baseline) method exhibited a substantially lower classification performance under this protocol, with an accuracy of 72.35% but a macro F1-score of only 24.90%. Furthermore, when applying grayscale visualization to the code section only (Grayscale, code only), the accuracy demonstrated a significant decline to 32.37%, while the macro F1-score was 37.38%.

## 2) ANALYSIS OF EXPERIMENT RESULTS

## a: BYTE-BASED VISUALIZATION EXPERIMENT RESULTS ANALYSIS

The byte-based visualization experiment (Table 6) provides a performance baseline across all 46 families. The performance gap between KDEBinViz and the grayscale baseline appears more modest in this general dataset compared to the code structure-based experiment (Table 7). This difference is expected. This dataset is a heterogeneous mix, combining the packer and packaging tools families (where layout-dependent patterns are acute) with other malware and benign families. Crucially, many variants in this general dataset may only differ in their data or resource sections (e.g.,.data or.rsrc), not in their code structure. The baseline grayscale method, which visualizes raw byte textures, can still effectively capture these simple, non-structural changes in data and resources. This scenario represents grayscale's primary strength, which reduces the performance gap.

Therefore, the gap of 2.57 percentage points (91.91% vs. 89.34% macro F1-score) represents the averaged performance benefit of KDEBinViz, which captures both these data textures and the underlying statistical features more robustly. Even in this diluted scenario, KDEBinViz provides significantly higher stability. The grayscale method's accuracy was highly unstable, exhibiting a standard deviation of ± 4.46%. In contrast, the KDE (BASE) methods were approximately three times more stable (e.g., ± 1.41% and ± 1.49%).

FIGURE 18. t-SNE projection of the CNN feature space for the code structure-based dataset (14 families). (a) Grayscale (baseline) features show poor separability, forming a single chaotic cluster. (b) KDEBinViz (Basic Block Size) features form distinct, well-separated clusters.

<!-- image -->

Furthermore, these results highlight the critical impact of the proposed outlier removal technique (BASE). The block histogram (RAW, KDE) method, which did not remove outliers, performed poorly (82.78% macro F1-score). However, after applying the BASE expansion (with outlier removal), its performance substantially increased by 7.63 percentage points to 90.41%, achieving the highest accuracy (92.10%) in this experiment. This demonstrates that even for general byte-based classification, properly handling statistical outliers-a core feature of KDEBinViz-is critical for robust performance.

## b: CODE STRUCTURE-BASED VISUALIZATION EXPERIMENT RESULTS ANALYSIS

The code structure-based experiment, summarized in Table 7, reveals the most critical finding of this study and highlights the limitations of the baseline grayscale method under a rigorous, leakage-controlled protocol. The raw byte array (Grayscale, baseline) method achieved a macro F1-score of only 24.90%, with high instability ( ± 11.53% std. in accuracy). This low macro F1-score is further explained by the raw byte array (Grayscale, code only) experiment. By removing file headers and data sections, this method's accuracy (which is equivalent to the micro F1-score) collapsed from 72.35% to 32.37%. This result strongly suggests that the baseline grayscale model (72.35% Acc) was achieving its high accuracy not by learning code, but by simply overfitting to layout-dependent patterns (e.g., headers) associated with the dataset's majority class. When these superficial patterns were removed (code only), the model could no longer identify even the majority class, causing its accuracy to collapse.

This entire experimental setup, as specified in Section IV-D3, forces a true generalization test. The model must learn the generalized structural signature of the entire family (family\_name) from one set of groups, and then apply that knowledge to unseen, structurally distinct groups (other group\_ids) from the same family in the test set.

The results are clear: the grayscale methods (macro F1-scores of 24.90% and 37.38%) showed significant limitations in this generalization test, likely having memorized superficial, group-specific textures. In stark contrast, the KDEBinViz methods successfully learned a robust, familywide statistical signature. The basic block size (BASE, KDE) method, for example, achieved a 97.59% macro F1-score with high stability ( ± 0.07% std. in accuracy). This gap of 72.69 percentage points (97.59% vs. 24.90%) clearly illustrates that KDEBinViz learns the actual structural features required for generalization. This quantitative gap is visually confirmed by the confusion matrices in Figure 17.

The grayscale-based method (a) revealed that misclassified classes were distributed extensively, whereas KDEBinViz (b) maintained clearer boundaries between classes. In particular, there was minimal confusion between classes with structurally distinct density patterns in KDEBinViz because the KDE-based visualization effectively highlighted the local density concentrations of these classes, enabling the CNN to effectively learn these structural patterns as discriminative features. Conversely, the grayscale-based approach resulted in substantial ambiguity between classes, exhibiting comparable pixel distributions. This indicates that visualization based on rudimentary pixel distributions failed to adequately mirror the inherent structural variations, thereby impeding the capacity of the CNN model to discern the boundaries between classes.

These stark differences in the confusion matrices can be fundamentally explained by the t-SNE projections of the feature spaces, shown in Figure 18. (a) confirms that the features learned from the grayscale images are not separable; the 14 families collapse into a single, chaotic cluster, making the classification task nearly impossible. This visually demonstrates why the grayscale model failed the generalization test. In sharp contrast, (b) shows that the features learned from KDEBinViz are highly separable. The 14 families form distinct, dense ''islands'' (e.g., the nsis variants, upx variants, and the main themida cluster). This high degree of separability in the feature space is what allowed the CNN to achieve the near-perfect diagonal in Figure 17 (b) and the 97.59% macro F1-score.

## c: EFFECT ANALYSIS BASED ON EXPANSION METHODS

The EXTEND and SQUARE\_EXTEND methods accentuate high-density regions by expanding sequences proportionally to their value (or its square), thereby maximizing their visual representation. As predicted, these methods exhibited an increased sensitivity to intricate structural disparities. This heightened sensitivity led to mixed results in classification: while instruction count (EXTEND) improved the macro F1-score by 3.18 percentage points over BASE (93.14% vs. 89.96%), basic block size (SQUARE\_EXTEND) showed a decline of 1.34 percentage points (96.25% vs. 97.59%) (Table 7). This suggests a potential trade-off: while amplifying subtle features can sometimes confuse a CNN model by overemphasizing minor intra-class variations, this same difference amplification effect can be highly beneficial for human analysts. By visually maximizing the subtle structural differences between two seemingly similar variants, these methods can significantly aid in manual analysis and triage, even when not chosen as the primary input for the automated classification model.

<!-- image -->

## d: EFFECT ANALYSIS OF OUTLIER REMOVAL

The effect of outlier removal is one of the clearest quantitative findings in this study, as demonstrated by the block histogram (KDE) comparison in Table 6. The RAW method (without outlier removal) performed poorly, achieving a macro F1-score of only 82.78%-significantly lower than even the grayscale baseline (89.34%). In stark contrast, applying the BASE expansion (which includes outlier removal) substantially increased the macro F1-score by 7.63 percentage points to 90.41%. This outcome provides clear quantitative evidence that minimizing visual distortion from statistical outliers is critical for enhancing the stability and generalization capability of CNN model training on this type of data.

## V. DISCUSSION

To address the limitations of existing byte-based grayscale visualization methods in fully reflecting the structural context of executable files, particularly in terms of input optimization for CNN-based classification models [8], [9], we propose KDEBinViz, a novel visualization method based on KDE. KDEBinViz extracts the structural information of executable files, such as the number of instructions, block size of basic blocks, and raw byte arrays, into input sequences. These sequences are then converted into 2D images using KDE-based visualization to form a suitable input for CNN training.

The experimental results confirm the central hypothesis of this work: KDEBinViz's density-based representation enables CNNs to learn robust, generalizable structural features, while the conventional grayscale method overfits to superficial, layout-dependent patterns. This was most evident in the rigorous code structure-based experiment (Table 7), where the grayscale method failed the generalization test (24.90% macro F1-score), while KDEBinViz successfully identified nuanced sub-family signatures (97.59% macro F1-score).

These observations naturally raise the question of each preprocessing step's isolated contribution. Although ablation is the standard approach to quantify such effects, we prioritize establishing KDEBinViz's representation and end-to-end benefit. Accordingly, we report partial evidence (e.g., Table 6, Table 7; Figure 13, 16; Section IV-E2c, IV-E2d) and leave a controlled, one-factor-at-a-time ablation-with fixed data splits, model, and training budget-for future work.

Moreover, the outlier removal process within KDEBinViz (Section III-B4) directly enhanced the learning stability and generalization performance of the CNN model. Outlier removal by KDEBinViz is an effective technique for mitigating the visual distortion caused by rare extreme outliers. Furthermore, it increases the structural consistency of the input by highlighting the central density regions. This contributes to the enhanced learning stability and generalization performance of the CNN model and exerts a favorable influence on the reduction of false positives.

<!-- image -->

Several studies have sought to enhance the efficacy of CNN inputs by implementing attention-based CNN structures [3], [28] or designing inputs utilizing the PE section information [16], [17], [21]. The aforementioned studies reconstructed the input of CNNs based on the meta-information in executable files. However, KDEBinViz is intrinsically different in that it is designed to allow CNN models to learn structural density patterns directly by intuitively representing them in the form of images, which are structural features inherent to the input sequence itself. This design contributed to enhanced classification performance and visual interpretability of structural features.

In KDEBinViz, the KDE image is rendered once per file as an offline, cached step. Let n denote the number of structural samples and R the per-axis grid resolution (thus R 2 evaluation points). With our grid-based KDE realization using Seaborn's kdeplot() function, runtime scales as O ( nR 2 ) and memory as O ( R 2 ). We acknowledge that total preprocessing time can increase for very large datasets; nevertheless, because this preprocessing is single-shot and R provides an explicit accuracy-efficiency knob, its cost is typically modest in the context of our training and inference pipeline, and the structure-aware smoothing is consistent with the gains observed over grayscale baselines. As a practical note, our structural sequences exhibit many repeated or plateau values; by applying a run-length-weighted compression (Algorithm 2) that collapses identical runs with a cap while preserving mass via weights, we further reduce the effective input passed to KDE and may shorten preprocessing time.

However, it is important to note that this study had some limitations. First, the extraction of structural information and the implementation of visualization transformations necessitate the establishment of intricate pipelines, which can augment the overall analysis time when processing voluminous datasets. Second, fundamental block-based static analysis is susceptible to accuracy degradation when applied to executables employing code obfuscation or multilayer packing. This is a prevalent limitation of existing static analysis-based methodologies. Third, KDEBinViz is a density-based visualization method; therefore, its ability to directly reconstruct or interpret the execution flow or program control intent is limited. Furthermore, the visualization quality and potentially classification performance may be influenced by the KDE parameter settings (e.g., the bandwidth adjustment factor (bw\_adjust), grid size (gridsize), and threshold). A comprehensive sensitivity analysis of these parameters remains an area for future work. Nevertheless, the findings of this study demonstrate that KDE-based visualization of executable structural features can be an effective way to improve both executable classification performance and structural feature interpretability in CNN-based models.

Future work will extend KDEBinViz beyond file-level classification to fine-grained static analysis under realistic obfuscation and multilayer packing. We plan to develop structure-recovery techniques that mitigate distorted control flow and section layouts and reliably extract key units (e.g., control-flow paths and basic blocks) from heavily transformed binaries. Building on these capabilities, we will investigate sub-file structure identification to match specific libraries and recurring code fragments, enabling applications such as malware-variant detection, code-reuse analysis, and open-source component attribution. These extensions are intended to improve the scalability and practical utility of static-analysis pipelines. In addition, to more rigorously substantiate the observed improvements, we will conduct formal statistical significance tests (e.g., paired t-test or Wilcoxon signed-rank test) over repeated randomized cross-validation splits and additional datasets.

## VI. CONCLUSION

In this study, we propose KDEBinViz, a novel visualization method to overcome the limitations of existing grayscale approaches. This technique converts structural features, extracted via static analysis, into 2D density-based images that can be used as input for CNN-based classification models. Furthermore, the outlier removal technique employed in this study enhances the quality of the input sequences and improves their visual consistency, thereby contributing to the learning stability and generalization performance of the model. The use of various scaling methodologies contributes to accentuating the intricacies of regional patterns in structural characteristics with enhanced clarity.

This study demonstrates that the KDE-based visualization method, which reflects the structural characteristics of executable files, is an effective approach for achieving robust classification performance. We validated this under a rigorous, leakage-controlled protocol (Section IV-D3) designed to test true generalization against structurally similar subfamilies. The experimental results showed clear differences in performance. On the challenging code structure-based dataset (Table 7), the baseline grayscale method showed significant limitations in generalization, achieving a 24.90% macro F1-score. In contrast, KDEBinViz demonstrated an ability to learn the nuanced, family-wide statistical features, achieving a 97.59% macro F1-score. This represents a performance gap of 72.69 percentage points. Furthermore, KDEBinViz also maintained a consistent improvement of 2.57 percentage points in macro F1-score on the general byte-based dataset (Table 6).

These findings demonstrate that KDEBinViz provides a robust, structure-aware representation that allows CNNs to learn generalizable features rather than superficial, layout-dependent patterns, thereby enhancing the structure recognition ability and generalization performance of CNN

models. Furthermore, this study provides a solid foundation for future work, which will aim to address complex obfuscation and advanced packing techniques, as well as to enable more detailed code fragment identification.

## REFERENCES

- [1] Y.-S. Liu, Y.-K. Lai, Z.-H. Wang, and H.-B. Yan, ''A new learning approach to malware classification using discriminative feature extraction,'' IEEE Access , vol. 7, pp. 13015-13023, 2019.
- [2] E. Raff, J. Barker, J. Sylvester, R. N. Brandon, B. Catanzaro, and C. Nicholas, ''Malware detection by eating a whole EXE,'' in Proc. Workshops 32nd AAAI Conf. Artif. Intell. (AAAI-18), Artif. Intell. Cyber Secur. (AICS) . New Orleans, LA, USA: AAAI Press, Feb. 2017, pp. 268-276. [Online]. Available: https://cdn.aaai.org/ocs/ws/ws0432/16422-75958-1PB.pdf
- [3] M. F. Rafique, M. Ali, A. S. Qureshi, A. Khan, and A. M. Mirza, ''Malware classification using deep learning based feature extraction and wrapper based feature selection technique,'' 2019, arXiv:1910.10958 .
- [4] O. Aslan and R. Samet, ''A comprehensive review on malware detection approaches,'' IEEE Access , vol. 8, pp. 6249-6271, 2020.
- [5] Y. Ye, T. Li, D. Adjeroh, and S. S. Iyengar, ''A survey on malware detection using data mining techniques,'' ACM Comput. Surv. , vol. 50, no. 3, pp. 1-40, Jun. 2017.
- [6] Y. LeCun, L. Bottou, Y. Bengio, and P. Haffner, ''Gradient-based learning applied to document recognition,'' Proc. IEEE , vol. 86, no. 11, pp. 2278-2324, Nov. 1998.
- [7] M. Kalash, M. Rochan, N. Mohammed, N. D. B. Bruce, Y. Wang, and F. Iqbal, ''Malware classification with deep convolutional neural networks,'' in Proc. 9th IFIP Int. Conf. New Technol., Mobility Secur. (NTMS) , Paris, France, Feb. 2018, pp. 1-5.
- [8] L. Nataraj, S. Karthikeyan, G. Jacob, and B. S. Manjunath, ''Malware images: Visualization and automatic classification,'' in Proc. 8th Int. Symp. Visualizat. Cyber Secur. Pittsburgh, PA, USA: Association for Computing Machinery, Jul. 2011, pp. 1-7.
- [9] D. Gibert, C. Mateu, and J. Planes, ''The rise of machine learning for detection and classification of malware: Research developments, trends and challenges,'' J. Netw. Comput. Appl. , vol. 153, Mar. 2020, Art. no. 102526.
- [10] B. Yuan, J. Wang, D. Liu, W. Guo, P. Wu, and X. Bao, ''Byte-level malware classification based on Markov images and deep learning,'' Comput. Secur. , vol. 92, May 2020, Art. no. 101740.
- [11] Y. Yu, B. Cai, K. Aziz, X. Wang, J. Luo, M. S. Iqbal, P. Chakrabarti, and T. Chakrabarti, ''Semantic lossless encoded image representation for malware classification,'' Sci. Rep. , vol. 15, no. 1, p. 7997, Mar. 2025.
- [12] M. Brosolo, V. Puthuvath, K. Asmitha, R. Rehiman, and M. Conti, ''SoK: Visualization-based malware detection techniques,'' in Proc. 19th Int. Conf. Availability, Rel. Secur. Vienna, Austria: Association for Computing Machinery, Jul. 2024, pp. 1-13.
- [13] Y. Gao, H. Hasegawa, Y. Yamaguchi, and H. Shimada, ''Malware detection by control-flow graph level representation learning with graph isomorphism network,'' IEEE Access , vol. 10, pp. 111830-111841, 2022.
- [14] V. Malhotra, K. Potika, and M. Stamp, ''A comparison of graph neural networks for malware classification,'' J. Comput. Virol. Hacking Techn. , vol. 20, no. 1, pp. 53-69, Jul. 2023.
- [15] B. W. Silverman, Density Estimation for Statistics and Data Analysis . London, U.K.: Chapman &amp; Hall, 1986.
- [16] H. Deng, C. Guo, G. Shen, Y. Cui, and Y. Ping, ''MCTVD: A malware classification method based on three-channel visualization and deep learning,'' Comput. Secur. , vol. 126, Mar. 2023, Art. no. 103084.
- [17] S. Li, J. Wang, Y. Song, and S. Wang, ''Tri-channel visualised malicious code classification based on improved ResNet,'' Appl. Intell. , vol. 54, no. 23, pp. 12453-12475, Sep. 2024.
- [18] A. Bensaoud, J. Kalita, and M. Bensaoud, ''A survey of malware detection using deep learning,'' Mach. Learn. Appl. , vol. 16, Jun. 2024, Art. no. 100546.
- [19] S. J. Makkawy, A. H. Alblwi, M. J. De Lucia, and K. E. Barner, ''Improving Android malware detection with entropy bytecode-to-image encoding framework,'' in Proc. 33rd Int. Conf. Comput. Commun. Netw. (ICCCN) , Jul. 2024, pp. 1-9.
- [20] T. M. Mohammed, L. Nataraj, S. Chikkagoudar, S. Chandrasekaran, and B. S. Manjunath, ''Malware detection using frequency domain-based image visualization and deep learning,'' in Proc. Annu. Hawaii Int. Conf. Syst. Sci. , Jan. 2021, pp. 7132-7141.
- [21] M. Xiao, C. Guo, G. Shen, Y. Cui, and C. Jiang, ''Imagebased malware classification using section distribution information,'' Comput. Secur. , vol. 110, Nov. 2021, Art. no. 102420.
- [22] S. Seneviratne, R. Shariffdeen, S. Rasnayaka, and N. Kasthuriarachchi, ''Self-supervised vision transformers for malware detection,'' IEEE Access , vol. 10, pp. 103121-103135, 2022.
- [23] M. M. Belal and D. M. Sundaram, ''Global-local attention-based butterfly vision transformer for visualization-based malware classification,'' IEEE Access , vol. 11, pp. 69337-69355, 2023.
- [24] B. Cui, H. Wang, Y. Qi, H. Chen, Q. Yuan, D. Liu, and X. Zhou, ''HERLViT: A hybrid enhanced vision transformer based on regional-local attention for malware detection,'' Comput., Mater. Continua , vol. 85, no. 3, pp. 5531-5553, 2025.
- [25] S. Bavishi and S. Modi, ''Accelerating malware classification: A vision transformer solution,'' 2024, arXiv:2409.19461 .
- [26] A. Abusitta, M. Q. Li, and B. C. M. Fung, ''Malware classification and composition analysis: A survey of recent developments,'' J. Inf. Secur. Appl. , vol. 59, Jun. 2021, Art. no. 102828.
- [27] B. Wu, Y. Xu, and F. Zou, ''Malware classification by learning semantic and structural features of control flow graphs,'' in Proc. IEEE 20th Int. Conf. Trust, Secur. Privacy Comput. Commun. (TrustCom) . Shenyang, China: IEEE, Oct. 2021, pp. 540-547.
- [28] G. Xiao, J. Li, Y. Chen, and K. Li, ''MalFCS: An effective malware classification framework with automated feature extraction based on deep convolutional neural networks,'' J. Parallel Distrib. Comput. , vol. 141, pp. 49-58, Jul. 2020.
- [29] D. Vasan, M. Alazab, S. Wassan, B. Safaei, and Q. Zheng, ''Image-based malware classification using ensemble of CNN architectures (IMCEC),'' Comput. Secur. , vol. 92, May 2020, Art. no. 101748.
- [30] S. Venkatraman and M. Alazab, ''Use of data visualisation for zero-day malware detection,'' Secur. Commun. Netw. , vol. 2018, pp. 1-13, Dec. 2018.
- [31] J. Kim and C. Scott, ''Robust kernel density estimation,'' J. Mach. Learn. Res. , vol. 13, no. 1, pp. 2529-2565, 2012. [Online]. Available: https://jmlr.org/papers/v13/kim12b.html
- [32] P. Humbert, B. L. Bars, L. Minvielle, and N. Vayatis, ''Robust kernel density estimation with median-of-means principle,'' in Proc. 39th Int. Conf. Mach. Learn. , Jul. 2020, pp. 9444-9465. [Online]. Available: https://proceedings.mlr.press/v162/humbert22a.html
- [33] E. Panjei, L. Gruenwald, E. Leal, C. Nguyen, and S. Silvia, ''A survey on outlier explanations,'' VLDB J. , vol. 31, no. 5, pp. 977-1008, Sep. 2022.
- [34] J. Clemens, ''Automatic classification of object code using machine learning,'' Digit. Invest. , vol. 14, pp. S156-S162, Aug. 2015.
- [35] H. S. Anderson and P. Roth, ''EMBER: An open dataset for training static PE malware machine learning models,'' 2018, arXiv:1804.04637 .
- [36] A. Paszke et al., ''PyTorch: An imperative style, high-performance deep learning library,'' in Proc. Adv. Neural Inf. Process. Syst. , vol. 32, 2019, pp. 8026-8037. [Online]. Available: http://papers.neurips.cc/paper/9015pytorch-an-imperative-style-high-performance-deep-learning-library.pdf
- [37] National Security Agency. (2019). Ghidra: Software Reverse Engineering Framework . Accessed: Jan. 2025. [Online]. Available: https://ghidrasre.org/
- [38] M. Waskom, ''Seaborn: Statistical data visualization,'' J. Open Source Softw. , vol. 6, no. 60, p. 3021, Apr. 2021.
- [39] E. Klinger and D. Starkweather. Phash: The Open Source Perceptual Hash Library . Accessed: Nov. 4, 2025. [Online]. Available: https://www.phash.org/
- [40] (2020). Malwarebazaar: Malware Sample Exchange . Accessed: Jan. 2025. [Online]. Available: https://bazaar.abuse.ch/
- [41] Horsicq. Detect it Easy (Die) . Accessed: Nov. 4, 2025. [Online]. Available: https://github.com/horsicq/Detect-It-Easy

<!-- image -->

<!-- image -->

IEEE AccesS'

- [42] K. He, X. Zhang, S. Ren, and J. Sun, ''Deep residual learning for image recognition,'' in Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR) , Las Vegas, NV, USA, Jun. 2016, pp. 770-778.
- [43] F. Zhuang, Z. Qi, K. Duan, D. Xi, Y. Zhu, H. Zhu, H. Xiong, and Q. He, ''A comprehensive survey on transfer learning,'' Proc. IEEE , vol. 109, no. 1, pp. 43-76, Jan. 2021.
- [44] J. Yosinski, J. Clune, Y. Bengio, and H. Lipson, ''How transferable are features in deep neural networks?'' in Proc. Adv. Neural Inf. Process. Syst. , vol. 27, 2014, pp. 3320-3328.
- [45] D. Vasan, M. Alazab, S. Wassan, H. Naeem, B. Safaei, and Q. Zheng, ''IMCFN: Image-based malware classification using fine-tuned convolutional neural network architecture,'' Comput. Netw. , vol. 171, Apr. 2020, Art. no. 107138.
- [46] G. Liu, D. Caragea, X. Ou, and S. Roy, ''The impact of train-test leakage on machine learning-based Android malware detection,'' 2024, arXiv:2410.19364 .
- [47] M. Sokolova and G. Lapalme, ''A systematic analysis of performance measures for classification tasks,'' Inf. Process. Manage. , vol. 45, no. 4, pp. 427-437, Jul. 2009.

<!-- image -->

JUN-SEOB KIM received the B.S. degree in computer engineering from Chungbuk National University, in 1997, and the M.S. degree in information security from Sejong University, South Korea, in 2022, where he is currently pursuing the Ph.D. degree with the Department of Computer and Information Security. His research interests include malware analysis and endpoint security.

<!-- image -->

KI-WOONG PARK (Member, IEEE) received the B.S. degree in computer science from Yonsei University and the M.S. and Ph.D. degrees in computer science and electrical engineering from KAIST. From 2008 to 2009, he was a Graduate Researcher with Microsoft Research Asia and Microsoft Research Redmond and a Researcher with the National Security Research Institute (NSRI), in 2012. He has a passionate interest in designing, building, and analyzing secure systems,

especially for cloud computing systems, networked systems, and embedded systems. He is a member of the IEEE Computer Society and ACM.